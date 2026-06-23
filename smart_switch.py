import asyncio
from kasa import SmartDevice

# CHANGE THIS to your switch's IP address
KASA_SWITCH_IP = "192.168.1.50"

async def main():
    device = SmartDevice(KASA_SWITCH_IP)
    await device.update()

    print(f"Device found: {device.alias}")
    print(f"Current state: {'ON' if device.is_on else 'OFF'}")

    # Toggle the switch
    if device.is_on:
        print("Turning OFF...")
        await device.turn_off()
    else:
        print("Turning ON...")
        await device.turn_on()

    await device.update()
    print(f"New state: {'ON' if device.is_on else 'OFF'}")

if __name__ == "__main__":
    asyncio.run(main())
