"""Sync a bounded scratchpad snapshot with Pocket over Bluetooth."""
import argparse
import asyncio
from pocket.telemetry import traced, span, attributes
from pocket.storage import add_scratchpad_item, get_scratchpad_items, set_scratchpad_done

WRITE_UUID = "cc4e0002-8c19-4c70-a82a-f5201117a902"
NOTIFY_UUID = "cc4e0003-8c19-4c70-a82a-f5201117a902"
MAX_ITEMS = 20
MAX_TEXT = 120


def snapshot_messages(items):
    if len(items) > MAX_ITEMS:
        raise ValueError(f"Pocket supports at most {MAX_ITEMS} items")
    messages = [f"B:{len(items)}".encode("ascii")]
    for item in items:
        item_id, done, text = item["id"], item["done"], item["text"]
        if not 0 < item_id <= 999999 or done not in (0, 1):
            raise ValueError("Pocket requires item IDs between 1 and 999999")
        if not text or len(text) > MAX_TEXT or not all(32 <= ord(c) <= 126 for c in text):
            raise ValueError(f"Item {item_id} must be 1–{MAX_TEXT} printable ASCII characters")
        messages.append(f"I:{item_id}:{done}".encode("ascii"))
        for offset in range(0, len(text), 18):
            messages.append(("T:" + text[offset:offset + 18]).encode("ascii"))
        messages.append(b"E")
    messages.append(b"Z")
    return messages


def signature(items):
    return tuple((item["id"], item["text"], item["done"]) for item in items)


@traced("ble.snapshot")
async def send_snapshot(client, messages, queue, pending_actions):
    attributes(**{"ble.frame_count": len(messages)})
    for message in messages:
        if message.startswith(b"I:"):
            item_id = int(message.split(b":", 2)[1])
            with span("ble.snapshot_item", item_id=item_id):
                pass
        await client.write_gatt_char(WRITE_UUID, message, response=True)
        while True:
            reply = await asyncio.wait_for(queue.get(), timeout=5)
            if reply == b"K":
                with span("ble.ack"):
                    pass
                break
            if reply == b"N":
                attributes(**{"ble.acknowledgement": "rejected"})
                raise ValueError("Pocket rejected the snapshot")
            if reply.startswith(b"S:") or reply == b"R":
                pending_actions.append(reply)


async def run_bridge():
    try:
        from bleak import BleakClient, BleakScanner, BleakError
    except ImportError as exc:
        raise SystemExit("Install BLE dependencies with: uv sync") from exc

    print("BLE test is unauthenticated. Use non-private items only.")
    while True:
        try:
            print("Looking for Pocket-Scratchpad...")
            device = await BleakScanner.find_device_by_name("Pocket-Scratchpad", timeout=10)
            if device is None:
                continue
            queue = asyncio.Queue(maxsize=32)
            pending_actions = []

            def on_notification(_sender, data):
                try:
                    queue.put_nowait(bytes(data))
                except asyncio.QueueFull:
                    print("Notification queue full; reconnect to resync.")

            async with BleakClient(device) as client:
                with span("ble.connected"):
                    pass
                await client.start_notify(NOTIFY_UUID, on_notification)
                items = get_scratchpad_items()
                await send_snapshot(client, snapshot_messages(items), queue, pending_actions)
                last_snapshot = signature(items)
                print(f"Connected. Synced {len(items)} item(s). Ctrl+C to stop.")
                while client.is_connected:
                    if pending_actions:
                        message = pending_actions.pop(0)
                    else:
                        try:
                            message = await asyncio.wait_for(queue.get(), timeout=2)
                        except asyncio.TimeoutError:
                            items = get_scratchpad_items()
                            if signature(items) != last_snapshot:
                                await send_snapshot(client, snapshot_messages(items), queue, pending_actions)
                                last_snapshot = signature(items)
                            continue
                    try:
                        if message == b"R":
                            items = get_scratchpad_items()
                            await send_snapshot(client, snapshot_messages(items), queue, pending_actions)
                            last_snapshot = signature(items)
                            continue
                        parts = message.decode("ascii").split(":")
                        if len(parts) != 3 or parts[0] != "S" or not parts[1].isdigit() or parts[2] not in ("0", "1"):
                            continue
                        item_id = int(parts[1])
                        with span("ble.item_update", item_id=item_id):
                            if set_scratchpad_done(item_id, parts[2] == "1"):
                                await client.write_gatt_char(
                                    WRITE_UUID, f"A:{item_id}:{parts[2]}".encode("ascii"), response=True
                                )
                                attributes(**{"ble.acknowledgement": "sent"})
                                print(f"Item {item_id} saved:", "done" if parts[2] == "1" else "not done")
                    except UnicodeDecodeError:
                        continue
        except (BleakError, OSError, TimeoutError) as exc:
            with span("ble.disconnected", error_type=type(exc).__name__):
                pass
            print(f"Connection lost: {exc}")
        except ValueError as exc:
            print(f"Cannot sync: {exc}")
            await asyncio.sleep(5)
        await asyncio.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("text")
    sub.add_parser("list")
    connect = sub.add_parser("connect")
    connect.add_argument("id", type=int, nargs="?", help="Legacy argument; all items are synced")
    args = parser.parse_args()
    if args.command == "add":
        if len(get_scratchpad_items()) >= MAX_ITEMS:
            parser.error(f"Pocket supports at most {MAX_ITEMS} items in this version")
        try:
            snapshot_messages([{"id": 1, "done": 0, "text": args.text}])
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Saved item {add_scratchpad_item(args.text)}")
    elif args.command == "list":
        for item in get_scratchpad_items():
            print(f"{item['id']}: [{'x' if item['done'] else ' '}] {item['text']}")
    else:
        try:
            snapshot_messages(get_scratchpad_items())
        except ValueError as exc:
            parser.error(str(exc))
        try:
            asyncio.run(run_bridge())
        except KeyboardInterrupt:
            print("\nPocket bridge stopped.")


if __name__ == "__main__":
    main()
