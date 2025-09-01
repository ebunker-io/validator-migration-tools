import requests
import os
import json
import time
import sys
import argparse
import logging
from typing import List, Tuple, Iterable

CHUNK_SIZE = 100
BEACON_RPC = 'http://127.0.0.1:3500'
BEACONCHA_RPC = 'https://beaconcha.in/api/v1/validator/'
# BEACONCHA_RPC = 'https://hoodi.beaconcha.in/api/v1/validator/'
GENESIS_TIMESTAMP = 1606824023  # Eth2.0 genesis timestamp (December 1, 2020)
# GENESIS_TIMESTAMP = 1742213400 # hoodi genesis timestamp
PUBKEYS_FILE_PATH = 'pubkeys.txt'
MAX_MISS_GWEI = 70000
DEFAULT_KEYSTORE_DIR = 'validator_keys'
REQUEST_TIMEOUT = 10

def chunk_array(arr: List[str], chunk_size: int) -> Iterable[List[str]]:
    for i in range(0, len(arr), chunk_size):
        yield arr[i:i + chunk_size]

def cal_current_epoch_and_slot(genesis_timestamp: int) -> Tuple[int, int]:
    current_timestamp = int(time.time())
    seconds_per_slot = 12
    slots_per_epoch = 32

    current_slot = (current_timestamp - genesis_timestamp) // seconds_per_slot
    current_epoch = current_slot // slots_per_epoch

    logging.info(f"Current Slot: {current_slot}")
    logging.info(f"Current Epoch: {current_epoch}")
    return current_epoch, current_slot

def read_pubkeys_file(file_path: str) -> List[str]:
    with open(file_path, 'r') as file:
        return [line.strip() for line in file if line.strip()]

def fetch_validator_statuses(beacon_rpc: str, slot: int, chunk: List[str]):
    url = f"{beacon_rpc}/eth/v1/beacon/states/{slot}/validators?id={','.join(chunk)}"
    response = requests.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()['data']

def verify_keystore_files(keystore_dir: str, pubkeys_to_search: List[str]):
    found_pubkeys: List[str] = []

    for root, _, files in os.walk(keystore_dir):
        for file in files:
            if file.endswith('.json') and file.startswith('keystore-'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='ISO-8859-1') as f:
                        data = json.load(f)
                        if 'pubkey' in data:
                            found_pubkeys.append('0x' + data['pubkey'])
                except (json.JSONDecodeError, IOError) as e:
                    logging.error(f"Error reading {file_path}: {e}")

    # Verify pubkey consistency
    if sorted(found_pubkeys) == sorted(pubkeys_to_search):
        logging.info("Verification success: all pubkeys match and counts are equal.")
    else:
        logging.error("Verification failed: pubkeys mismatch or count differs.")
        logging.error(f"Found pubkeys: {found_pubkeys}")
        logging.error(f"Expected pubkeys: {pubkeys_to_search}")
        logging.error(f"Extra in found_pubkeys: {set(found_pubkeys) - set(pubkeys_to_search)}")
        logging.error(f"Missing from found_pubkeys: {set(pubkeys_to_search) - set(found_pubkeys)}")

def get_active_validators(pubkeys: List[str], beaconcha_rpc: str = 'https://beaconcha.in/api/v1/validator/'):
    headers = {'content-type': 'application/json'}
    validator_details = []
    active_count = 0
    active_pubkeys: List[str] = []
    inactive_pubkeys: List[str] = []

    for pubkey in pubkeys:
        response = requests.get(beaconcha_rpc + pubkey, headers=headers, timeout=REQUEST_TIMEOUT)
        if response.status_code == 400:
            # Treat 400 as inactive validator (not found)
            inactive_pubkeys.append(pubkey)
            logging.info(f"inactive, {pubkey}")
            continue
        else:
            response.raise_for_status()
        validator_detail = response.json()['data']
        validator_details.append(validator_detail)
        if validator_detail.get('status') == 'active_online':
            active_count += 1
            active_pubkeys.append(pubkey)
            logging.info(f"active, {pubkey}")
        else:
            inactive_pubkeys.append(pubkey)
            logging.info(f"inactive, {pubkey}")

    logging.info(f"active count: {active_count}")
    logging.debug(f"active_pubkeys: {active_pubkeys}")
    logging.debug(f"inactive_pubkeys: {inactive_pubkeys}")
    return validator_details, active_count, active_pubkeys

def duties(epoch: int):
    url = BEACON_RPC + "/eth/v1/validator/duties/proposer/%s" % epoch
    ret = requests.get(url, timeout=REQUEST_TIMEOUT).json()
    data = ret['data']
    return data

def head_slot():
    url = BEACON_RPC + "/eth/v1/beacon/headers"
    ret = requests.get(url, timeout=REQUEST_TIMEOUT).json()
    return ret['data'][0]['header']['message']['slot']

def duties_report(pubkeys_list: List[str]):
    slot = head_slot()
    epoch = int(int(slot) / 32)
    duty_report(epoch, pubkeys_list)
    duty_report(epoch + 1, pubkeys_list)

def duty_report(epoch: int, pubkeys_list: List[str]):
    item_list = duties(epoch)

    duty_pubkeys: List[str] = []
    for item in item_list:
        pubkey = item['pubkey']
        if pubkey in pubkeys_list:
            duty_pubkeys.append(pubkey)
    logging.info(f'duty check, epoch: {epoch}, pubkey count: {len(duty_pubkeys)}')
    logging.debug(f'duty pubkeys: {duty_pubkeys}')

def compare_pubkeys_pubkeys1_pubkeys2():
    # Compare whether contents of pubkeys equals pubkeys1 + pubkeys2
    pubkeys = read_pubkeys_file('pubkeys')
    pubkeys1 = read_pubkeys_file('pubkeys1')
    pubkeys2 = read_pubkeys_file('pubkeys2')

    combined_pubkeys1_2 = pubkeys1 + pubkeys2

    pubkeys_sorted = sorted(pubkeys)
    combined_pubkeys1_2_sorted = sorted(combined_pubkeys1_2)

    if pubkeys_sorted == combined_pubkeys1_2_sorted:
        logging.info("pubkeys equals pubkeys1 + pubkeys2 (after sorting)")
    else:
        logging.error("pubkeys differs from pubkeys1 + pubkeys2 (after sorting)")

def _configure_logging(verbosity: int):
    level = logging.WARNING
    if verbosity == 1:
        level = logging.INFO
    elif verbosity >= 2:
        level = logging.DEBUG
    logging.basicConfig(format='[%(levelname)s] %(message)s', level=level)


def main():
    global BEACON_RPC, BEACONCHA_RPC
    parser = argparse.ArgumentParser(
        description='Check validator statuses and duties.',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        epilog=(
            'Examples:\n'
            '  python check_status.py -v pubkey --keystore-dir validator_keys --pubkeys-file pubkeys.txt\n'
            '  python check_status.py -v duty --beacon-rpc http://127.0.0.1:3500 --pubkeys-file pubkeys.txt\n'
            '  python check_status.py -v beacon --beacon-rpc http://127.0.0.1:3500 --pubkeys-file pubkeys.txt\n'
            '  python check_status.py -v beaconcha --pubkeys-file pubkeys.txt\n'
        ),
    )
    parser.add_argument('--beacon-rpc', default=BEACON_RPC, help='Beacon node HTTP endpoint')
    parser.add_argument('--beaconcha-rpc', default=BEACONCHA_RPC, help='beaconcha API base url')
    parser.add_argument('--genesis', type=int, default=GENESIS_TIMESTAMP, help='Genesis timestamp')
    parser.add_argument('--pubkeys-file', default=PUBKEYS_FILE_PATH, help='Path to pubkeys file')
    parser.add_argument('--keystore-dir', default=DEFAULT_KEYSTORE_DIR, help='Path to keystore directory')
    parser.add_argument('--chunk-size', type=int, default=CHUNK_SIZE, help='Chunk size for batched requests')
    parser.add_argument('--max-miss-gwei', type=int, default=MAX_MISS_GWEI, help='Max allowed negative earning (gwei) per slot')
    parser.add_argument('-v', '--verbose', action='count', default=0, help='Increase verbosity (use -vv for debug)')

    subparsers = parser.add_subparsers(dest='command')

    subparsers.add_parser('pubkey', help='Verify keystore pubkeys against list')
    subparsers.add_parser('duty', help='Report proposer duties for current and next epoch for given pubkeys')
    subparsers.add_parser('beacon', help='Check validator earning status via beacon node')
    subparsers.add_parser('beaconcha', help='Check validator activity via beaconcha API')

    args = parser.parse_args()
    _configure_logging(args.verbose)

    BEACON_RPC = args.beacon_rpc
    BEACONCHA_RPC = args.beaconcha_rpc

    # If no subcommand provided, show help and exit gracefully
    if not args.command:
        parser.print_help()
        return

    if args.command == 'pubkey':
        verify_keystore_files(args.keystore_dir, read_pubkeys_file(args.pubkeys_file))
        return

    if args.command == 'duty':
        pubkeys_list = read_pubkeys_file(args.pubkeys_file)
        duties_report(pubkeys_list)
        return

    if args.command == 'beacon':
        start_time = time.time()

        pubkeys_list = read_pubkeys_file(args.pubkeys_file)
        _, current_slot = cal_current_epoch_and_slot(args.genesis)

        active_validator_indices: List[str] = []
        inactive_validator_indices: List[str] = []

        for chunk in chunk_array(pubkeys_list, args.chunk_size):
            try:
                status_current = fetch_validator_statuses(BEACON_RPC, current_slot, chunk)
                status_last_1 = fetch_validator_statuses(BEACON_RPC, current_slot - 32, chunk)
                status_last_2 = fetch_validator_statuses(BEACON_RPC, current_slot - 64, chunk)
            except requests.RequestException as e:
                logging.error(f"Error fetching validator statuses: {e}")
                continue

            for validator in status_current:
                current_balance = validator['balance']
                balance_last_1 = next((obj['balance'] for obj in status_last_1 if obj['index'] == validator['index']), None)
                balance_last_2 = next((obj['balance'] for obj in status_last_2 if obj['index'] == validator['index']), None)

                if balance_last_1 is None or balance_last_2 is None:
                    continue

                earn_last_1 = int(current_balance) - int(balance_last_1)
                earn_last_2 = int(balance_last_1) - int(balance_last_2)

                if earn_last_1 <= 0 and earn_last_2 <= 0 and earn_last_1 > -args.max_miss_gwei and earn_last_2 > -args.max_miss_gwei:
                    inactive_validator_indices.append(validator['index'])
                else:
                    active_validator_indices.append(validator['index'])

        logging.info(f"Active validators: {active_validator_indices}")
        logging.info(f"Inactive validators: {inactive_validator_indices}")
        logging.info(f"Active validator count: {len(active_validator_indices)}")
        logging.info(f"Inactive validator count: {len(inactive_validator_indices)}")

        if len(active_validator_indices) <= 0:
            logging.info("All validators had negative earnings for two consecutive slots. Migration is allowed.")
        else:
            logging.warning("Some validators had positive earnings. Migration is NOT allowed.")

        end_time = time.time()
        elapsed_time = end_time - start_time
        logging.info(f"Script execution time: {elapsed_time:.2f} seconds")
        return

    if args.command == 'beaconcha':
        pubkeys_list = read_pubkeys_file(args.pubkeys_file)
        get_active_validators(pubkeys_list, BEACONCHA_RPC)
        return


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logging.warning("Interrupted by user")
