import asyncio
from kasa import Discover

# Your discovered devices
DEVICES = {
    "living_room": "192.168.1.6",      # Living Room Light - KP115
    "yumna_light": "192.168.1.5",      # Yumna light - KP115
    "room_light": "192.168.1.9",       # Room light - KL135 (dimmable color)
}

# Default device to control
DEFAULT_DEVICE = DEVICES["living_room"]

async def control_device(device_ip, action="toggle"):
    """Control a smart device
    
    Args:
        device_ip: IP address of the device
        action: "toggle", "on", or "off"
    """
    try:
        device = await Discover.discover_single(device_ip)
        await device.update()

        print(f"\n📱 Device: {device.alias}")
        print(f"   IP: {device_ip}")
        print(f"   Current state: {'🟢 ON' if device.is_on else '🔴 OFF'}")
        
        if action == "toggle":
            if device.is_on:
                print(f"   Action: Turning OFF...")
                await device.turn_off()
            else:
                print(f"   Action: Turning ON...")
                await device.turn_on()
        elif action == "on":
            print(f"   Action: Turning ON...")
            await device.turn_on()
        elif action == "off":
            print(f"   Action: Turning OFF...")
            await device.turn_off()
        
        # Update and show new state
        await device.update()
        print(f"   New state: {'🟢 ON' if device.is_on else '🔴 OFF'}")
        
        # Show power consumption if available
        try:
            power = device.get_status("current_power")
            if power:
                print(f"   Power consumption: {power.value} W")
        except:
            pass
        
        await device.disconnect()
        return True
    except Exception as e:
        print(f"❌ Error controlling device at {device_ip}: {e}")
        return False

async def main():
    """Main function to control devices"""
    print("=== Kasa Smart Device Controller ===")
    
    # Example: Toggle the living room light
    await control_device(DEFAULT_DEVICE, action="toggle")
    
    # Example: Turn on Yumna light
    # await control_device(DEVICES["yumna_light"], action="on")
    
    # Example: Turn off room light
    # await control_device(DEVICES["room_light"], action="off")

if __name__ == "__main__":
    asyncio.run(main())
