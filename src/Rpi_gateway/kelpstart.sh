#!/usr/bin/env bash
# Set python version to 3.7.17
export PYENV_VERSION=3.7.17

# winter@kelpnet
cd ~/source/Rpi_gateway/kelp-app && node app.js &
cd ~/source/Rpi_gateway/kelp-master && python kelp-master.py

# bd@raspberrypi
# cd ~/Rpi_gateway/kelp-app && node app.js &
# cd ~/Rpi_gateway/kelp-master && python kelp-master.py
