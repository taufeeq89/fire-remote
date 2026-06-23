import tkinter as tk
import os
import threading
from tkinter import Canvas
import math
import time
import subprocess
import wave
import io
import struct
import tempfile

# Global variable for latency tracking
latency_start = 0

# Sound feedback configuration
ENABLE_SOUND = True  # Set to False to disable all sounds

# Cache for generated sounds
_sound_cache = {}

def generate_wav_bytes(frequency, duration_ms, sample_rate=44100):
    """Generate WAV file bytes for a sine wave
    
    Args:
        frequency: Frequency in Hz
        duration_ms: Duration in milliseconds
        sample_rate: Sample rate in Hz
    
    Returns:
        bytes of WAV file data
    """
    duration_s = duration_ms / 1000.0
    num_samples = int(sample_rate * duration_s)
    frames = []
    
    # Generate sine wave samples
    for i in range(num_samples):
        sample = int(32767 * 0.3 * math.sin(2 * math.pi * frequency * i / sample_rate))
        frames.append(struct.pack('<h', sample))
    
    audio_data = b''.join(frames)
    
    # Create WAV file in memory
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 2 bytes per sample
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data)
    
    return wav_buffer.getvalue()

def play_beep(frequency=1000, duration=50):
    """Play a beep sound through laptop speakers using PowerShell
    
    Args:
        frequency: Frequency in Hz (default 1000)
        duration: Duration in milliseconds (default 50)
    """
    if not ENABLE_SOUND:
        return
    
    def _play():
        try:
            # Check cache first
            cache_key = (frequency, duration)
            if cache_key not in _sound_cache:
                _sound_cache[cache_key] = generate_wav_bytes(frequency, duration)
            
            wav_data = _sound_cache[cache_key]
            
            # Create a temporary WAV file in temp directory
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False, dir=tempfile.gettempdir()) as tmp:
                tmp.write(wav_data)
                tmp_path = tmp.name
            
            try:
                # Use PowerShell to play the sound through default speakers
                # This is more reliable than winsound.PlaySound()
                ps_command = f'''
$sound = New-Object System.Media.SoundPlayer "{tmp_path}"
$sound.PlaySync()
'''
                subprocess.Popen(
                    ["powershell", "-NoProfile", "-Command", ps_command],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            finally:
                # Clean up temp file after a delay
                def cleanup():
                    time.sleep(1)
                    try:
                        os.unlink(tmp_path)
                    except:
                        pass
                
                threading.Thread(target=cleanup, daemon=True).start()
        except Exception as e:
            pass  # Silently ignore if playback fails
    
    # Play in a separate thread to avoid blocking UI
    threading.Thread(target=_play, daemon=True).start()

# Sound patterns for different button types
def beep_navigation():
    """High-pitched beep for navigation buttons"""
    play_beep(1200, 40)

def beep_media():
    """Medium-pitched beep for media controls"""
    play_beep(1000, 50)

def beep_volume():
    """Lower-pitched beep for volume controls"""
    play_beep(800, 40)

def beep_color():
    """Double beep for color buttons"""
    play_beep(1100, 30)
    time.sleep(0.02)
    play_beep(1100, 30)

# Function to safely execute ADB actions (non-blocking, optimized for low latency)
def send_key(code, button=None):
    global latency_start
    
    # Intelligent beep based on button type
    if code in [19, 20, 21, 22, 3, 4]:  # Navigation buttons
        beep_navigation()
    elif code in [24, 25]:  # Volume buttons
        beep_volume()
    elif code in [183, 184, 185, 186]:  # Color buttons
        beep_color()
    elif code in [87, 88, 85]:  # Media controls (next, previous, play/pause)
        beep_media()
    else:  # Default beep for all other buttons
        play_beep()
    
    latency_start = time.time()
    
    def execute():
        try:
            # Use subprocess without timeout for reliability
            subprocess.Popen(["adb", "shell", "input", "keyevent", str(code)], 
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            latency = (time.time() - latency_start) * 1000  # Convert to ms
            print(f"Key {code} sent | Latency: {latency:.1f}ms")
            if button:
                button.config(bg="#555555")
                root.after(100, lambda: button.config(bg=button.original_bg))
        except Exception as e:
            print(f"Error sending key {code}: {e}")
    
    thread = threading.Thread(target=execute, daemon=True)
    thread.start()

# Function to show keyboard (non-blocking)
def show_keyboard():
    play_beep()  # Play beep when button is clicked
    thread = threading.Thread(target=lambda: (
        subprocess.Popen(["adb", "shell", "input", "method", "list"], 
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen(["adb", "shell", "am", "broadcast", "-a", 
                         "com.android.intent.action.SHOW_INPUT_METHOD_PICKER"], 
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ), daemon=True)
    thread.start()

# Function for play/pause with multiple keycode attempts
def send_play_pause():
    # Try MEDIA_PLAY_PAUSE (keycode 85) first, which should be more universal
    send_key(85)

# Main Window setup - Fire TV Style
root = tk.Tk()
root.title("Fire TV Remote Control")
root.geometry("400x800")
root.configure(bg="#1a1a1a", highlightthickness=0)
root.resizable(False, False)

# Keyboard event bindings
def on_key_press(event):
    key = event.keysym.lower()
    
    # D-Pad navigation
    if key == "up":
        send_key(19)
    elif key == "down":
        send_key(20)
    elif key == "left":
        send_key(21)
    elif key == "right":
        send_key(22)
    
    # OK/Enter button
    elif key == "return":
        send_key(23)
    
    # Navigation buttons
    elif key == "home":
        send_key(3)
    elif key == "backspace":
        send_key(4)
    elif key == "question":
        send_key(4)  # Back button with "?"
    
    # Media controls
    elif key == "space":
        send_play_pause()  # Play/Pause
    elif key == "braceleft" or key == "bracketleft":
        send_key(88)  # Rewind (MEDIA_PREVIOUS)
    elif key == "braceright" or key == "bracketright":
        send_key(87)  # Forward (MEDIA_NEXT)
    
    # Volume controls
    elif key == "plus" or key == "equal":
        send_key(24)  # Volume +
    elif key == "minus":
        send_key(25)  # Volume -
    
    # Channel controls
    elif key == "bracketup" or key == "page_up":
        send_key(166)  # Channel +
    elif key == "bracketdown" or key == "page_down":
        send_key(167)  # Channel -
    
    # Color buttons
    elif key == "r":
        send_key(183)  # Red
    elif key == "g":
        send_key(184)  # Green
    elif key == "y":
        send_key(185)  # Yellow
    elif key == "b":
        send_key(186)  # Blue
    
    # Other controls
    elif key == "m":
        send_key(82)   # Menu
    elif key == "k":
        show_keyboard()  # Keyboard

# Bind keyboard events
root.bind("<KeyPress>", on_key_press)

# Status bar at top
status_frame = tk.Frame(root, bg="#0a0a0a", height=50)
status_frame.pack(fill=tk.X, padx=0, pady=0)
status_frame.pack_propagate(False)

status_label = tk.Label(status_frame, text="Living Room TV", font=("Arial", 16, "bold"), bg="#0a0a0a", fg="#00ccff")
status_label.pack(side=tk.LEFT, padx=15, pady=10)

# Circular D-Pad Frame (main control area)
dpad_canvas = Canvas(root, width=280, height=280, bg="#1a1a1a", highlightthickness=0)
dpad_canvas.pack(pady=20)

# Draw circular background for D-pad
circle_x, circle_y = 140, 140
circle_radius = 130
dpad_canvas.create_oval(circle_x - circle_radius, circle_y - circle_radius,
                        circle_x + circle_radius, circle_y + circle_radius,
                        fill="#2a2a2a", outline="#444444", width=2)

# Create center circle for OK button
center_radius = 40
dpad_canvas.create_oval(circle_x - center_radius, circle_y - center_radius,
                        circle_x + center_radius, circle_y + center_radius,
                        fill="#333333", outline="#555555", width=2)

# Button positioning for D-pad (on canvas)
def create_dpad_button(canvas, text, angle, x, y, radius, key_code):
    btn = tk.Button(root, text=text, font=("Arial", 12, "bold"), 
                    width=5, height=2, bg="#444444", fg="white", 
                    relief=tk.FLAT, highlightthickness=0,
                    activebackground="#666666", activeforeground="white",
                    command=lambda: send_key(key_code))
    btn.original_bg = "#444444"
    root.button_map = getattr(root, 'button_map', {})
    root.button_map[text] = btn
    return btn

# Create D-pad buttons
up_btn = tk.Button(root, text="▲", font=("Arial", 16, "bold"), 
                   width=4, height=1, bg="#444444", fg="white", 
                   relief=tk.FLAT, highlightthickness=0,
                   activebackground="#666666",
                   command=lambda: send_key(19))
up_btn.original_bg = "#444444"
dpad_canvas.create_window(140, 40, window=up_btn)

down_btn = tk.Button(root, text="▼", font=("Arial", 16, "bold"), 
                     width=4, height=1, bg="#444444", fg="white", 
                     relief=tk.FLAT, highlightthickness=0,
                     activebackground="#666666",
                     command=lambda: send_key(20))
down_btn.original_bg = "#444444"
dpad_canvas.create_window(140, 240, window=down_btn)

left_btn = tk.Button(root, text="◄", font=("Arial", 16, "bold"), 
                     width=4, height=1, bg="#444444", fg="white", 
                     relief=tk.FLAT, highlightthickness=0,
                     activebackground="#666666",
                     command=lambda: send_key(21))
left_btn.original_bg = "#444444"
dpad_canvas.create_window(40, 140, window=left_btn)

right_btn = tk.Button(root, text="►", font=("Arial", 16, "bold"), 
                      width=4, height=1, bg="#444444", fg="white", 
                      relief=tk.FLAT, highlightthickness=0,
                      activebackground="#666666",
                      command=lambda: send_key(22))
right_btn.original_bg = "#444444"
dpad_canvas.create_window(240, 140, window=right_btn)

# Center OK button
ok_btn = tk.Button(root, text="OK", font=("Arial", 12, "bold"), 
                   width=6, height=2, bg="#666666", fg="white", 
                   relief=tk.FLAT, highlightthickness=0,
                   activebackground="#888888",
                   command=lambda: send_key(23))
ok_btn.original_bg = "#666666"
dpad_canvas.create_window(140, 140, window=ok_btn)

# Quick Controls Row 1 (Power, Keyboard, Apps, Menu)
quick_frame1 = tk.Frame(root, bg="#1a1a1a", highlightthickness=0)
quick_frame1.pack(pady=10)

tk.Button(quick_frame1, text="⊙", font=("Arial", 14, "bold"), width=4, height=1, bg="#333333", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#555555",
          command=lambda: send_key(26)).pack(side=tk.LEFT, padx=5)

tk.Button(quick_frame1, text="⌨", font=("Arial", 14, "bold"), width=4, height=1, bg="#3366ff", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#5588ff",
          command=show_keyboard).pack(side=tk.LEFT, padx=5)

tk.Button(quick_frame1, text="⊞", font=("Arial", 14, "bold"), width=4, height=1, bg="#333333", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#555555",
          command=lambda: send_key(2)).pack(side=tk.LEFT, padx=5)

tk.Button(quick_frame1, text="☰", font=("Arial", 14, "bold"), width=4, height=1, bg="#333333", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#555555",
          command=lambda: send_key(82)).pack(side=tk.LEFT, padx=5)

# Volume, Channel, and Power Controls Row (Fire TV Style with rounded pill buttons)
volume_channel_frame = tk.Frame(root, bg="#1a1a1a", highlightthickness=0)
volume_channel_frame.pack(pady=15)

# Left Volume Pill (Vertical stacked)
volume_pill = tk.Frame(volume_channel_frame, bg="#1a1a1a", highlightthickness=0)
volume_pill.pack(side=tk.LEFT, padx=10)

tk.Label(volume_pill, text="VOL", font=("Arial", 8, "bold"), bg="#1a1a1a", fg="#999999").pack()

vol_up_btn = tk.Button(volume_pill, text="＋", font=("Arial", 12, "bold"), width=5, height=1, bg="#3366ff", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#5588ff",
          command=lambda: send_key(24))
vol_up_btn.pack(pady=2)

vol_down_btn = tk.Button(volume_pill, text="−", font=("Arial", 12, "bold"), width=5, height=1, bg="#3366ff", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#5588ff",
          command=lambda: send_key(25))
vol_down_btn.pack(pady=2)

# Center Power/TV/Mute Button
center_frame = tk.Frame(volume_channel_frame, bg="#1a1a1a", highlightthickness=0)
center_frame.pack(side=tk.LEFT, padx=5)

tk.Label(center_frame, text="", bg="#1a1a1a").pack(pady=10)

tk.Button(center_frame, text="📺", font=("Arial", 16, "bold"), width=4, height=2, bg="#444444", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#666666",
          command=lambda: send_key(121)).pack(pady=2)  # TV power

mute_btn = tk.Button(center_frame, text="🔕", font=("Arial", 12, "bold"), width=4, height=1, bg="#ff6633", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#ff8855",
          command=lambda: send_key(91))
mute_btn.pack(pady=2)

# Right Channel Pill (Vertical stacked)
channel_pill = tk.Frame(volume_channel_frame, bg="#1a1a1a", highlightthickness=0)
channel_pill.pack(side=tk.LEFT, padx=10)

tk.Label(channel_pill, text="CH", font=("Arial", 8, "bold"), bg="#1a1a1a", fg="#999999").pack()

ch_up_btn = tk.Button(channel_pill, text="▲", font=("Arial", 12, "bold"), width=5, height=1, bg="#66cc33", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#88dd55",
          command=lambda: send_key(166))
ch_up_btn.pack(pady=2)

ch_down_btn = tk.Button(channel_pill, text="▼", font=("Arial", 12, "bold"), width=5, height=1, bg="#66cc33", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#88dd55",
          command=lambda: send_key(167))
ch_down_btn.pack(pady=2)

# Navigation Row (Home, Back)
nav_frame = tk.Frame(root, bg="#1a1a1a", highlightthickness=0)
nav_frame.pack(pady=10)

tk.Button(nav_frame, text="⌂ HOME", font=("Arial", 10, "bold"), width=10, bg="#aa44ff", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#cc66ff",
          command=lambda: send_key(3)).pack(side=tk.LEFT, padx=5)

tk.Button(nav_frame, text="← BACK", font=("Arial", 10, "bold"), width=10, bg="#555555", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#777777",
          command=lambda: send_key(4)).pack(side=tk.LEFT, padx=5)

# Media Controls Row (Play, Pause, Rewind, Forward)
media_frame = tk.Frame(root, bg="#1a1a1a", highlightthickness=0)
media_frame.pack(pady=10)

tk.Button(media_frame, text="⏮", font=("Arial", 14, "bold"), width=5, height=1, bg="#ff9933", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#ffaa55",
          command=lambda: send_key(88)).pack(side=tk.LEFT, padx=3)

tk.Button(media_frame, text="⏸", font=("Arial", 14, "bold"), width=3, height=1, bg="#33ff99", fg="black",
          relief=tk.FLAT, highlightthickness=0, activebackground="#55ffaa",
          command=send_play_pause).pack(side=tk.LEFT, padx=3)

tk.Button(media_frame, text="⏭", font=("Arial", 14, "bold"), width=5, height=1, bg="#ff9933", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#ffaa55",
          command=lambda: send_key(87)).pack(side=tk.LEFT, padx=3)

# Color Buttons Row
color_frame = tk.Frame(root, bg="#1a1a1a", highlightthickness=0)
color_frame.pack(pady=10)

tk.Button(color_frame, text="●", font=("Arial", 14), width=3, height=1, bg="#ff3333", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#ff5555",
          command=lambda: send_key(183)).pack(side=tk.LEFT, padx=3)

tk.Button(color_frame, text="●", font=("Arial", 14), width=3, height=1, bg="#33cc33", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#55dd55",
          command=lambda: send_key(184)).pack(side=tk.LEFT, padx=3)

tk.Button(color_frame, text="●", font=("Arial", 14), width=3, height=1, bg="#ffff33", fg="black",
          relief=tk.FLAT, highlightthickness=0, activebackground="#ffff55",
          command=lambda: send_key(185)).pack(side=tk.LEFT, padx=3)

tk.Button(color_frame, text="●", font=("Arial", 14), width=3, height=1, bg="#3333ff", fg="white",
          relief=tk.FLAT, highlightthickness=0, activebackground="#5555ff",
          command=lambda: send_key(186)).pack(side=tk.LEFT, padx=3)

# Status/Latency display at bottom
latency_frame = tk.Frame(root, bg="#0a0a0a", height=30)
latency_frame.pack(fill=tk.X, padx=0, pady=0, side=tk.BOTTOM)
latency_frame.pack_propagate(False)

latency_label = tk.Label(latency_frame, text="Latency: -- ms", font=("Arial", 9), bg="#0a0a0a", fg="#00ff00")
latency_label.pack(side=tk.LEFT, padx=15, pady=5)

root.mainloop()
