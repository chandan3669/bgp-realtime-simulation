# BGP Live Dataset Collector

This project collects real-time BGP updates from **RIPE RIS Live** and saves them to a local **CSV file**.

## What this project does

- Connects to the RIPE RIS Live WebSocket feed.
- Subscribes to live BGP messages.
- Extracts announcement and withdrawal events.
- Writes each event into a CSV file in your local folder.
- Supports optional filters for collector host and peer ASN.
- Keeps running until you stop it, or for a limited number of minutes if you choose.

## Technology Used

- **Python 3.14**
- **RIPE RIS Live WebSocket API** for live BGP data
- **websocket-client** Python package for WebSocket connectivity
- **csv** module from the Python standard library for CSV output
- **argparse** for command-line options
- **pathlib** for local file handling

## Input Data Source

The script uses the public RIPE RIS Live stream:

- WebSocket URL: `wss://ris-live.ripe.net/v1/ws/?client=bgp-dataset-copilot`

RIS Live provides live BGP messages from RIPE RIS collectors around the world.

## Output

The script saves data to a CSV file such as:

- `bgp_live_updates.csv`

Each CSV row contains:

- `received_at`
- `event_timestamp`
- `event_type`
- `host`
- `peer`
- `peer_asn`
- `prefix`
- `next_hop`
- `as_path`
- `community`
- `message_id`
- `raw_message`

## What I Added

I created a Python collector script that:

- Opens a live WebSocket connection to RIS Live.
- Sends a subscription request.
- Reads incoming BGP messages.
- Converts each announcement or withdrawal into a flat CSV row.
- Appends the rows to a local CSV file.
- Creates the CSV header automatically if the file does not already exist.

## Files

- `bgp_live_to_csv.py` - main live collector script
- `run_bgp_live.bat` - one-click Windows launcher for the collector
- `README.md` - project instructions

## Installation

Install the required package first:

```bash
python -m pip install websocket-client
```

If you are using the same interpreter I used in this workspace, you can also run:

```bash
C:/Python314/python.exe -m pip install websocket-client
```

## How to Run

### One-click Windows launch

Double-click `run_bgp_live.bat` to start the collector with the default settings. It will:

- use the local `.venv` Python if it exists
- fall back to the system Python if needed
- install `websocket-client` automatically if it is missing
- save CSV output to `bgp_live_updates.csv` in this folder

You can also pass a duration in minutes if you want it to stop automatically:

```bash
run_bgp_live.bat 5
```

Run the collector with the default CSV output name:

```bash
C:/Python314/python.exe bgp_live_to_csv.py
```

Run it for 5 minutes and save to a custom file:

```bash
C:/Python314/python.exe bgp_live_to_csv.py --output bgp_live_updates.csv --minutes 5
```

Run it with a collector host filter:

```bash
C:/Python314/python.exe bgp_live_to_csv.py --host rrc00.ripe.net
```

Run it with a peer ASN filter:

```bash
C:/Python314/python.exe bgp_live_to_csv.py --peer-asn 3356
```

You can combine filters:

```bash
C:/Python314/python.exe bgp_live_to_csv.py --host rrc00.ripe.net --peer-asn 3356 --output filtered_bgp.csv
```

## Command-Line Options

- `--output` - path of the CSV file to write
- `--minutes` - stop after the given number of minutes. Use `0` to run until interrupted.
- `--host` - filter by RIS collector host such as `rrc00.ripe.net`
- `--peer-asn` - filter by peer ASN such as `3356`

## How It Works

1. The script connects to the RIS Live WebSocket endpoint.
2. It sends a subscription message.
3. It waits for `UPDATE` events.
4. For each event, it writes one row per announcement prefix or withdrawal prefix.
5. If an update has no prefixes, it still writes a row with the raw message data.

## Stopping the Script

- Press `Ctrl+C` to stop it manually.
- Or use `--minutes` to make it stop automatically.

## Notes

- This produces live data, so the CSV will grow while the collector runs.
- The feed is public, but message volume can be high.
- If you want a smaller dataset, use `--host` or `--peer-asn`.

## Example Output

A row may look like this conceptually:

- `peer = 194.68.123.157`
- `peer_asn = 9002`
- `prefix = 200.6.139.0/24`
- `event_type = UPDATE`

## Next Possible Improvements

- Add a date-based output filename.
- Add deduplication.
- Add logging to a text file.
- Split announcements and withdrawals into separate CSV files.
- Add support for other BGP feeds if you want more sources.



to run this in 1 cmmnd : .venv\Scripts\python.exe bgp_live_to_csv.py --output bgp_live_updates.csv --minutes 5
