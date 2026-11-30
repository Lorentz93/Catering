import serial
import csv
import re
from datetime import datetime
from pathlib import Path
import winsound

# ===========================
# CONFIGURATION
# ===========================
PORT = "COM6"
BAUD = 9600

# ===========================
# CONTAINER TYPES
# Tare values stored in LB
# ===========================
CONTAINERS = {
    "1": ("Hotel Pan", 3.5),
    "2": ("Half Pan", 2.8),
    "3": ("Sheet Pan", 2.0),
    "4": ("Others", 0.0),
}

# ===========================
# DAILY CSV FILE
# ===========================
data_folder = Path("scale/Data")
data_folder.mkdir(parents=True, exist_ok=True)

csv_file = data_folder / f"weights_{datetime.now():%Y%m%d}.csv"

# ===========================
# SERIAL CONNECTION
# ===========================
ser = serial.Serial(PORT, BAUD, timeout=1)

# ===========================
# CREATE CSV IF NEEDED
# ===========================
if not csv_file.exists():

    with open(csv_file, "w", newline="") as f:

        writer = csv.writer(f)

        writer.writerow([
            "Timestamp",
            "ItemCode",
            "ContainerType",
            "GrossWeight",
            "TareWeight",
            "NetWeight",
            "Unit"
        ])

# ===========================
# COUNT EXISTING RECORDS
# ===========================
with open(csv_file, "r", newline="") as f:
    record_count = max(0, sum(1 for _ in f) - 1)

# ===========================
# STARTUP
# ===========================
print("=" * 60)
print("SCALE CAPTURE SYSTEM")
print("=" * 60)
print(f"Connected to {PORT} @ {BAUD}")
print(f"Saving to: {csv_file}")
print("=" * 60)

try:

    while True:

        # ===========================
        # ITEM CODE ENTRY
        # ===========================
        while True:

            item_code = input(
                "\nItem Code ('exit' to quit): "
            ).strip().upper()

            if item_code.lower() in ["exit", "quit"]:
                raise KeyboardInterrupt

            if item_code:
                break

            print("Item Code cannot be blank.")

        # ===========================
        # CONTAINER SELECTION
        # ===========================
        print("\nAvailable Containers:")

        for key, (name, tare_lb) in CONTAINERS.items():

            print(
                f"{key}. {name} "
                f"(tare = {tare_lb} lb)"
            )

        while True:

            container_choice = input(
                "\nSelect Container: "
            ).strip()

            if container_choice in CONTAINERS:
                break

            print("Invalid container selection.")

        container_name, tare_lb = CONTAINERS[
            container_choice
        ]

        # ===========================
        # CLEAR OLD SERIAL DATA
        # ===========================
        ser.reset_input_buffer()

        print(
            "\nWaiting for PRINT button on scale..."
        )

        # ===========================
        # WAIT FOR SCALE DATA
        # ===========================
        while True:

            data = ser.read_all()

            if not data:
                continue

            text = data.decode(errors="ignore")

            print(
                f"Raw Data Received: {repr(text)}"
            )

            match = re.search(
                r'([\d.]+)\s*(lb|kg)',
                text,
                re.IGNORECASE
            )

            if not match:
                continue

            gross_weight = float(
                match.group(1)
            )

            unit = match.group(2).lower()

            # ===========================
            # CONVERT TARE TO MATCH UNIT
            # ===========================
            if unit == "lb":

                tare_weight = tare_lb

            elif unit == "kg":

                tare_weight = round(
                    tare_lb * 0.45359237,
                    3
                )

            else:

                print(
                    f"Unknown unit: {unit}"
                )

                continue

            # ===========================
            # CALCULATE NET WEIGHT
            # ===========================
            net_weight = round(
                gross_weight - tare_weight,
                3
            )

            # ===========================
            # REJECT NEGATIVE WEIGHTS
            # ===========================
            if net_weight < 0:

                winsound.Beep(500, 500)

                print("\n❌ ERROR")

                print(
                    f"Container : {container_name}"
                )

                print(
                    f"Gross Weight : "
                    f"{gross_weight} {unit}"
                )

                print(
                    f"Tare Weight : "
                    f"{tare_weight} {unit}"
                )

                print(
                    "Measurement rejected."
                )

                break

            timestamp = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            with open(
                csv_file,
                "a",
                newline=""
            ) as f:

                writer = csv.writer(f)

                writer.writerow([
                    timestamp,
                    item_code,
                    container_name,
                    gross_weight,
                    tare_weight,
                    net_weight,
                    unit
                ])

            record_count += 1

            winsound.Beep(1000, 200)

            print(
                f"\n✅ Saved #{record_count}"
            )

            print(
                f"Timestamp    : {timestamp}"
            )

            print(
                f"Item Code    : {item_code}"
            )

            print(
                f"Container    : {container_name}"
            )

            print(
                f"Gross Weight : "
                f"{gross_weight} {unit}"
            )

            print(
                f"Tare Weight  : "
                f"{tare_weight} {unit}"
            )

            print(
                f"Net Weight   : "
                f"{net_weight} {unit}"
            )

            break

except KeyboardInterrupt:

    print("\n\nClosing application...")

finally:

    ser.close()

    print("COM port closed.")
    print("Goodbye.")