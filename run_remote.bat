@echo off
cd /d C:\Users\tauft\Downloads\scrcpy-master\scrcpy-master
adb connect 192.168.1.7
timeout 2
start /B python remote.py
exit
