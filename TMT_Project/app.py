import streamlit as st
from web3 import Web3
from solcx import compile_source, set_solc_version
from forensic import verify_project
import os

DEMO_MODE = os.environ.get('TMT_DEMO', '0') == '1'

# Set the Solidity compiler version when not in demo mode
if not DEMO_MODE:
    set_solc_version('0.8.0')


def simulate_payment(amount: int) -> bool:
    # Demo: always succeeds
    return True


class _DemoContract:
    def __init__(self):
        self._credits = {}
        self._projects = {
            1: (1000, 0, False, False, '0xDEMO_CONTRACTOR'),
            2: (1500, 0, False, False, '0xDEMO_CONTRACTOR'),
        }

    class _Functions:
        def __init__(self, parent):
            self._p = parent

        def getCreditBalance(self, address):
            return _DemoCall(self._p._credits.get(address, 0))

        def mintCredits(self, amount):
            def _tx(opts):
                addr = opts.get('from')
                self._p._credits[addr] = self._p._credits.get(addr, 0) + int(amount)
                return '0xDEMO_TX'

            return _DemoTx(_tx)

        def getProject(self, project_id):
            return _DemoCall(self._p._projects[project_id])

        def allocateCredits(self, project_id, amount):
            def _tx(opts):
                budget, escrow, verified, frozen, contractor = self._p._projects[project_id]
                self._p._projects[project_id] = (
                    budget,
                    escrow + int(amount),
                    verified,
                    frozen,
                    contractor,
                )
                return '0xDEMO_TX'

            return _DemoTx(_tx)

        def submitVerificationResult(self, project_id, ok):
            def _tx(_opts):
                budget, escrow, _verified, frozen, contractor = self._p._projects[project_id]
                self._p._projects[project_id] = (
                    budget,
                    escrow,
                    bool(ok),
                    False if ok else True,
                    contractor,
                )
                return '0xDEMO_TX'

            return _DemoTx(_tx)

        def releaseFunds(self, _project_id):
            return _DemoTx(lambda _opts: '0xDEMO_TX')

    @property
    def functions(self):
        return _DemoContract._Functions(self)


class _DemoCall:
    def __init__(self, value):
        self._value = value

    def call(self):
        return self._value


class _DemoTx:
    def __init__(self, fn):
        self._fn = fn

    def transact(self, opts):
        return self._fn(opts)


def _get_contract():
    if not os.path.exists('contract_address.txt'):
        st.error('Contract not deployed. Run deploy_contract.py first.')
        st.stop()

    with open('contract_address.txt', 'r') as f:
        contract_address = f.read().strip()

    w3_local = Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))
    if not w3_local.is_connected():
        st.error('Ganache not reachable at http://127.0.0.1:8545.')
        st.stop()

    with open('TMT.sol', 'r') as f:
        source = f.read()

    compiled = compile_source(source)
    contract_interface = compiled['<stdin>:TMT']
    return w3_local, w3_local.eth.contract(address=contract_address, abi=contract_interface['abi'])


w3, contract = _get_contract()

# Sample projects with target GPS (UET Peshawar approx)
projects = [
    {
        'id': 1,
        'name': 'Install Solar Panels in Lab 4',
        'budget': 1000,
        'target_lat': 34.0151,
        'target_lon': 71.5249,
    },
    {
        'id': 2,
        'name': 'Upgrade Network Infrastructure',
        'budget': 1500,
        'target_lat': 34.0151,
        'target_lon': 71.5249,
    },
]

st.title('Track My Tax (TMT)')

user_address = st.text_input('Enter your wallet address (e.g., from Ganache accounts)')

if user_address:
    try:
        balance = contract.functions.getCreditBalance(user_address).call()
        st.write(f'Your Citizen Credits: {balance}')

        amount = st.number_input('Amount to pay (PKR)', min_value=0, value=500)
        if st.button('Pay & Mint Credits'):
            if simulate_payment(amount):
                st.success('Payment Successful!')
                tx = contract.functions.mintCredits(amount).transact({'from': user_address})
                if w3:
                    w3.eth.wait_for_transaction_receipt(tx)
                st.success('Credits Minted on Blockchain!')
                balance = contract.functions.getCreditBalance(user_address).call()
                st.write(f'Updated Credits: {balance}')
            else:
                st.error('Payment Failed')

        st.header('Participatory Budgeting')

        for p in projects:
            st.subheader(f"Project {p['id']}: {p['name']}")
            budget, escrow, verified, frozen, contractor = contract.functions.getProject(p['id']).call()

            status_text = (
                'Green (Verified & Ready)'
                if verified and not frozen
                else 'Red (Frozen)'
                if frozen
                else 'Yellow (In Progress)'
            )
            st.write(
                f'Budget: {budget}, Escrow Balance: {escrow}, Verified: {verified}, Frozen: {frozen}'
            )
            st.caption(status_text)

            alloc_amount = st.number_input(
                f"Allocate Credits to Project {p['id']}",
                min_value=0,
                key=f"alloc_{p['id']}",
            )
            if st.button(f"Allocate to Project {p['id']}", key=f"btn_alloc_{p['id']}"):
                if balance >= alloc_amount:
                    tx = contract.functions.allocateCredits(p['id'], alloc_amount).transact({'from': user_address})
                    if w3:
                        w3.eth.wait_for_transaction_receipt(tx)
                    st.success('Credits Allocated to Escrow (Locked by Contract State)!')
                    budget, escrow, verified, frozen, contractor = contract.functions.getProject(p['id']).call()
                    st.write(f'Updated Escrow: {escrow}')
                else:
                    st.error('Insufficient Credits')

            st.subheader(f"Verification for Project {p['id']}")
            uploaded_file = st.file_uploader(
                f"Upload Completion Photo for Project {p['id']}",
                type=['jpg', 'png'],
                key=f"upload_{p['id']}",
            )

            if uploaded_file is not None:
                image_path = f"uploaded_{p['id']}.jpg"
                with open(image_path, 'wb') as f:
                    f.write(uploaded_file.getbuffer())

                st.image(uploaded_file, caption='Uploaded Image')

                if st.button(f"Verify Project {p['id']}", key=f"btn_verify_{p['id']}"):
                    # Forensic pass/fail (GPS + AI image validation)
                    forensic_ok = verify_project(image_path, p['target_lat'], p['target_lon'])

                    # Submit result to contract (admin for demo)
                    admin_addr = w3.eth.accounts[0] if w3 else '0xDEMO_ADMIN'
                    tx = contract.functions.submitVerificationResult(p['id'], forensic_ok).transact({'from': admin_addr})
                    if w3:
                        w3.eth.wait_for_transaction_receipt(tx)

                    if forensic_ok:
                        st.success('Forensic Verification Passed. Releasing Funds...')
                        tx2 = contract.functions.releaseFunds(p['id']).transact({'from': admin_addr})
                        if w3:
                            w3.eth.wait_for_transaction_receipt(tx2)
                        st.success('Funds Released to Contractor!')
                    else:
                        st.error('Forensic Verification Failed: wrong GPS and/or AI validation failed. Project Frozen!')

                    budget, escrow, verified, frozen, contractor = contract.functions.getProject(p['id']).call()
                    st.write(f'Final Status -> Verified: {verified}, Frozen: {frozen}, Escrow: {escrow}')

    except Exception as e:
        st.error(f'Error: {e}')

