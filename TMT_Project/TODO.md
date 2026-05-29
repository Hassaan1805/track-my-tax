# TMT Closed-Loop Upgrade - TODO

- [x] Step 1: Update smart contract (`TMT.sol`) to support:
  - [x] freeze-on-failure state per project
  - [x] block `releaseFunds` when frozen
  - [x] verification submission function that sets `verified` or `frozen`

- [x] Step 2: Update forensic engine (`forensic.py`):
  - [x] implement real `validate_image()` using MobileNetV2 inference
  - [x] add lazy model loading to reduce Streamlit startup time


- [x] Step 3: Update Streamlit frontend (`app.py`) to match workflow:
  - [x] add `simulate_payment()` wrapper
  - [x] call contract freeze function when forensic fails
  - [x] call verify + release only on forensic success
  - [x] update UI status fields (Yellow/Green mapping)

- [x] Step 4: Update `README.md` with accurate testing instructions:
  - [x] how to trigger pass vs fail
  - [x] EXIF GPS requirement

- [x] Step 5: Run end-to-end test:
  - [ ] deploy contract
  - [ ] run streamlit
  - [ ] verify pass/fail scenarios on Ganache



