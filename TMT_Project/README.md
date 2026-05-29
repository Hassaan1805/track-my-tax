# Track-My-Tax (TMT) Project

This is a closed-loop accountability system for tax tracking using Streamlit, Ganache blockchain, and forensic logic.

## Setup Instructions

1. **Install Ganache**: Download and install Ganache from https://trufflesuite.com/ganache/. Start it to run a local blockchain network.

2. **Install Dependencies**:
   ```
   pip install -r requirements.txt
   ```

3. **Deploy Smart Contract**:
   ```
   python deploy_contract.py
   ```
   This will deploy the TMT.sol contract to Ganache and save the contract address.

4. **Run the Application**:
   ```
   streamlit run app.py
   ```

5. **Simulate the Workflow**:
   - Enter a wallet address from Ganache (e.g., Account 1).
   - Pay an amount to mint credits.
   - Allocate credits to a project.
   - Upload a photo with GPS metadata matching the target location.
   - Verify and release funds.

## Notes
- Ensure Ganache is running on http://127.0.0.1:8545.
- Verification checks **both**:
  1) Photo EXIF GPS matches the project target GPS (± 0.01 degrees)
  2) AI image validation attempts to detect solar/panel-related content using MobileNetV2 (demo keyword match on ImageNet labels)
- If verification fails, the contract marks the project as **Frozen** and `releaseFunds()` will revert.
- Photos must contain valid EXIF GPS metadata.

