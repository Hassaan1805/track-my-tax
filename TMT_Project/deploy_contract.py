from solcx import compile_source, install_solc, set_solc_version
from web3 import Web3

# Install and set Solidity compiler version
install_solc('0.8.0')
set_solc_version('0.8.0')

# Connect to Ganache
w3 = Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))

# Check connection
if not w3.is_connected():
    print("Failed to connect to Ganache")
    exit()

print("Connected to Ganache")

# Read Solidity contract
with open('TMT.sol', 'r') as f:
    source = f.read()

# Compile contract
compiled = compile_source(source)

# Get contract interface
contract_interface = compiled['<stdin>:TMT']

# Set default account
w3.eth.default_account = w3.eth.accounts[0]

# Deploy contract
TMT = w3.eth.contract(
    abi=contract_interface['abi'],
    bytecode=contract_interface['bin']
)

print("Deploying contract...")

tx_hash = TMT.constructor().transact()

tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

contract_address = tx_receipt.contractAddress

print(f'Contract deployed at: {contract_address}')

# Save contract address
with open('contract_address.txt', 'w') as f:
    f.write(contract_address)

# Connect to deployed contract
contract = w3.eth.contract(
    address=contract_address,
    abi=contract_interface['abi']
)

# Create sample projects
contract.functions.createProject(
    w3.eth.accounts[2],
    1000
).transact()

contract.functions.createProject(
    w3.eth.accounts[3],
    1500
).transact()

contract.functions.createProject(
    w3.eth.accounts[4],
    1800
).transact()

print("Sample projects created successfully")