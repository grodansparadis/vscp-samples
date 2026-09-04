#!/usr/bin/python
"""
// File: send_file_measurement.py
//
// Usage: echo 1.45 | send_file_measurement.py host user password guid type unit sensorindex zone subzone
// class is always = 1040 (str measurement)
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
// Copyright (C) 2000-2021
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
// LOG_FORMAT "%R %.2C"
//

# m h  dom mon dow   command
* * * * *  cd /root && touch ttt
* * * * *  cd /root && touch test.log && ./.venv/bin/python3 send_heartbeat.py >> test.log 2>&1
* * * * *  cd /root && ./.venv/bin/python3 send_cpu_temp.py
* * * * *  cd /root && ./.venv/bin/python3 send_gpu_temp.py


"""

import sys
import asyncio
import telnetlib3

# host user password guid type unit sensorindex zone, subzone
if ( len(sys.argv) < 6 ):
    sys.exit("Wrong number of parameters - aborting")

host = sys.argv[1]
user = sys.argv[2]
password = sys.argv[3]
guid = sys.argv[4]
type = sys.argv[5]

unit = 0
if ( len(sys.argv) > 6 ):
    unit = sys.argv[6]

sensorindex = 0
if ( len(sys.argv) > 7 ):
    sensorindex = sys.argv[7]

zone = 0
if ( len(sys.argv) > 8 ):
    zone = sys.argv[8]

subzone = 0
if ( len(sys.argv) > 9 ):
    subzone = sys.argv[9]


# Build one event per line from piped input
events = []
for line in sys.stdin:

    strvalue = line

    event = "3,"		# Priority=normal
    event += "1040,"		# Level II measurement (string)
    event += type + ","		# Event type
    event += ","		# DateTime
    event += "0,"		# Use interface timestamp
    event += "0,"  		# Use obid of interface
    event += guid 		# add GUID to event

    # Write value into the event (no line breaks)
    for ch in strvalue:
        if  ( ( 0x0a != ord(ch) ) and ( 0x0d != ord(ch) ) ):
            event += ","
            event += hex(ord(ch))

    print("event=" + event)
    events.append(event)


async def shell(reader, writer):
    rules = [
            ('+OK', 'user ' + user),
            ('+OK', 'pass ' + password),
            ]
    for ev in events:
        rules.append(('+OK', 'send ' + ev))
    rules.append(('+OK', 'quit'))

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

