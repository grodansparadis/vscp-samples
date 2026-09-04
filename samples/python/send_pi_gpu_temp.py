#!/usr/bin/python
"""
// File: send_pi_gpu_temp3.py
//
// Usage: send_pi_cpu_temp host user password [guid]
//        If no parameters are given they are read from .vscp-link-proto.conf
//        (one value per line: host, user, password, guid (optional))
//
// Described here https://github.com/grodansparadis/vscp-samples/tree/master/samples/python
//
// This program is free software; you can redistribute it and/or
// modify it under the terms of the GNU General Public License
// as published by the Free Software Foundation; either version
// 2 of the License, or (at your option) any later version.
//
// This file is part of the VSCP (http://www.vscp.org)
//
// Copyright (C) 2000-2026
// Ake Hedman, Grodans Paradis AB, <akhe@grodansparadis.com>
//
// This file is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU General Public License for more details.
//
// You should have received a copy of the GNU General Public License
// along with this file see the file COPYING.  If not, write to
// the Free Software Foundation, 59 Temple Place - Suite 330,
// Boston, MA 02111-1307, USA.
//
// cat /sys/class/thermal/thermal_zone0/temp

send_pi_gpu_temp3 host user password [guid]

Credentials can be stored in the local file in the script directory named .vscp-link-proto.conf. The file should
contain one value per line: host, user, password, and optionally guid. Lines starting with '#' are ignored.

# m h  dom mon dow   command
* * * * *  cd /root && touch ttt
* * * * *  cd /root && touch test.log && ./.venv/bin/python3 send_heartbeat.py >> test.log 2>&1
* * * * *  cd /root && ./.venv/bin/python3 send_cpu_temp.py
* * * * *  cd /root && ./.venv/bin/python3 send_gpu_temp.py


"""


import sys
import os
import uuid
import subprocess
import asyncio
import telnetlib3

def get_mac_address():
	"""Return MAC address of local machine as 'AA:BB:CC:DD:EE:FF'."""
	mac = uuid.getnode()
	return ':'.join('%02X' % ((mac >> (8 * i)) & 0xFF) for i in reversed(range(6)))

# Config file used when no command line parameters are given.
# Format: one value per line - host, user, password, guid (optional).
# Lines starting with '#' are ignored.
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".vscp-link-proto.conf")

guid = "-"

if ( len(sys.argv) >= 4 ):
	host = sys.argv[1]
	user = sys.argv[2]
	password = sys.argv[3]
	if ( len(sys.argv) > 4 ):
		guid = sys.argv[4]
elif ( len(sys.argv) == 1 ):
	try:
		with open(CONFIG_FILE) as f:
			params = [line.strip() for line in f
					if line.strip() and not line.lstrip().startswith('#')]
	except OSError as e:
		sys.exit("No parameters given and unable to read config file '%s' - aborting (%s)" % (CONFIG_FILE, e))
	if ( len(params) < 3 ):
		sys.exit("Config file '%s' must contain host, user and password - aborting" % CONFIG_FILE)
	host = params[0]
	user = params[1]
	password = params[2]
	if ( len(params) > 3 ):
		guid = params[3]
else:
	sys.exit("Wrong number of parameters - aborting")

# No GUID given - construct one from the MAC address of this machine
if ( guid == "-" ):
	guid = "FF:FF:FF:FF:FF:FF:FF:FE:" + get_mac_address() + ":00:02"

temperature = subprocess.run(["vcgencmd", "measure_temp"],
			capture_output=True, text=True, check=True).stdout
print(temperature)
temperature = temperature[5:9]
tempfloat = float( temperature )    

event = "3,"		# Priority=normal
event += "10,6,"	# Temperature
event += ","		# DateTime set to current by VSCP daemon
event += "0,"		# Use interface timestamp
event += "0,"  		# Use obid of interface
event += guid  + ","	# add GUID to event

# datacoding = String format| Celsius | sensor 0
datacoding = 0x40 | (1<<3) | 0
event += hex(datacoding)        # Add datacoding byte to event

# Make sure length is OK (max seven characters)
tempstr = str( tempfloat )
tempstr = tempstr.strip()
if ( len(tempstr) > 7 ):
    tempstr = tempstr[0:7]

# Write temperature into the event (not line breaks)
for ch in tempstr:
    event += ","
    event += hex(ord(ch))


async def shell(reader, writer):
    rules = [
            ('+OK', 'user admin'),
            ('+OK', 'pass secret'),
            ('+OK', 'send ' + event),
            ('+OK', 'quit'),
            ]

    ruleiter = iter(rules)
    expect, send = next(ruleiter)
    while True:
        outp = await reader.read(1024)
        if not outp:
          break

        if expect in outp:
            writer.write(send)
            writer.write('\r\n')
            try:
                expect, send = next(ruleiter)
            except StopIteration:
                break

        # display all server output
        print(outp, flush=True)

    # EOF
    print()

async def main():
  reader, writer = await telnetlib3.open_connection(host, 9598, shell=shell)
  await writer.protocol.waiter_closed


if __name__ == '__main__':
    asyncio.run(main())
