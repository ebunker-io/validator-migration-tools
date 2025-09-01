# validator-migration-tools
Tools for auditing and verifying Ethereum validators during migration. Includes scripts to check keystore–pubkey consistency, validator status, and assigned duties.

## Installation and Setup

### 1. Create Virtual Environment
```sh
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies
```sh
pip install requests
```

### 3. Prepare Public Key File
Create a text file containing validator public keys, one per line. You can reference `pubkeys.txt.example`:
```sh
cp pubkeys.txt.example pubkeys.txt
# Edit pubkeys.txt to add your validator public keys
```

## Usage

### check_status.py - Validator Status Checker

This script provides four different validator checking modes:

#### 1. Verify Keystore Public Key Consistency
Check if the public keys in the keystore directory match the specified public key list:
```sh
python3 check_status.py --keystore-dir validator_keys --pubkeys-file pubkeys.txt -v pubkey
```

#### 2. Check Proposer Duties
View proposer duty assignments for the specified public keys in the current and next epoch:
```sh
python3 check_status.py --beacon-rpc http://127.0.0.1:3500 --pubkeys-file pubkeys.txt -v duty
```

#### 3. Check Validator Status via Beacon Node
Check validator earning status through local beacon node to determine if migration is suitable:
```sh
python3 check_status.py --beacon-rpc http://127.0.0.1:3500 --pubkeys-file pubkeys.txt -v beacon
```

#### 4. Check Validator Activity Status via beaconcha API
Check validator online status using beaconcha.in API:
```sh
python3 check_status.py --pubkeys-file pubkeys.txt -v beaconcha
```

#### Main Parameters

- `--beacon-rpc`: Beacon node HTTP endpoint (default: http://127.0.0.1:3500)
- `--beaconcha-rpc`: beaconcha API base URL (default: https://beaconcha.in/api/v1/validator/)
- `--pubkeys-file`: Path to public keys file (default: pubkeys.txt)
- `--keystore-dir`: Path to keystore directory (default: validator_keys)
- `--genesis`: Genesis timestamp (default: 1606824023 - mainnet)
- `--chunk-size`: Chunk size for batched requests (default: 100)
- `--max-miss-gwei`: Maximum allowed negative earning per slot in gwei (default: 70000 gwei)
- `-v, --verbose`: Increase verbosity (use -vv for debug information)

#### Using Hoodi Testnet
To run on Hoodi testnet, modify the relevant parameters:
```sh
python3 check_status.py --beacon-rpc http://127.0.0.1:3500 --genesis 1742213400 --pubkeys-file pubkeys.txt -v beacon
```

### compare_pubkeys_keyshare.py - SSV Keyshare Public Key Comparison Tool

Check if the public keys in SSV Keyshare match the validator public key list:
```sh
python3 compare_pubkeys_keyshare.py -v pubkeys.txt keyshares-17548xxxxx.json
```

## License

This project is licensed under the **MIT License** - see the [LICENSE](./LICENSE) file for details.

---

© 2025 Ebunker
