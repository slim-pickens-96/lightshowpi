#!/usr/bin/env python3

#
# Licensed under the BSD license.  See full license in LICENSE file.
# http://www.lightshowpi.org/
#
# Author: Ken B

import cgi
import cgitb
import os
import sys
import configparser
from time import sleep

HOME_DIR = os.getenv("SYNCHRONIZED_LIGHTS_HOME")
# Guard the HTTP response from stray child output. The web server leaves
# the request socket open as a duplicate fd (> 2) in this CGI child, and a
# forked descendant can write the show's PID into the response through it,
# ahead of Content-type, which makes browsers show a blank page even though
# the show starts. Close every fd > 2 first (that kills the duplicate
# socket fd), then point fd 1 at /dev/null while we spawn children, and
# restore fd 1 just before printing the response.
import os as _os
_os.closerange(3, 1024)
import sys as _sys
_sys.stdout.flush()
_real_stdout_fd = _os.dup(1)
_devnull_fd = _os.open(_os.devnull, _os.O_WRONLY)
_os.dup2(_devnull_fd, 1)

sys.path.insert(0, HOME_DIR + '/py')
import hardware_controller 

state_file = HOME_DIR + '/web/microweb/config/webstate.cfg'
state = configparser.RawConfigParser()
state.read_file(open(state_file))
config_file = state.get('microweb','config')

hc = hardware_controller.Hardware(param_config=config_file)
cm = hc.cm

cgitb.enable()  # for troubleshooting
form = cgi.FieldStorage()
channelon = form.getvalue("channelon", "")
channeloff = form.getvalue("channeloff", "")
message = form.getvalue("message", "")

if message:
    if message == 'Shutdown':
        os.system('pkill -f "[s]tart_music_and_lights|[p]lay_sms|[c]heck_sms" > /dev/null 2>&1')
        os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
        os.system('pkill -f "chromium"')
        sleep(2.0)
#        hc.turn_off_lights()
        os.system("shutdown -h now")
    if message == 'Reboot':
        os.system('pkill -f "[s]tart_music_and_lights|[p]lay_sms|[c]heck_sms" > /dev/null 2>&1')
        os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
        os.system('pkill -f "chromium"')
        sleep(2.0)
#        hc.turn_off_lights()
        os.system("reboot")

if channelon:
    hc.initialize(False)
    os.system('pkill -f "[s]tart_music_and_lights|[p]lay_sms|[c]heck_sms" > /dev/null 2>&1')
    os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
    hc.set_light(int(channelon)-1,False,1.0)

if channeloff:
    hc.initialize(False)
    os.system('pkill -f "[s]tart_music_and_lights|[p]lay_sms|[c]heck_sms" > /dev/null 2>&1')
    os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
    hc.set_light(int(channeloff)-1,False,0.0)



os.dup2(_real_stdout_fd, 1)
os.close(_devnull_fd)
os.close(_real_stdout_fd)
print ("Content-type: text/html")
print

print ("""
<!DOCTYPE html>
<html>
    <head>
        <meta charset="utf-8">
        <title>LightShowPi Web Controls</title>
        <meta name="description" content="A very basic web interface for LightShowPi">
        <meta name="author" content="Ken B">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link rel="shortcut icon" href="/favicon.png">
        <meta name="mobile-web-app-capable" content="yes">
        <link rel="icon" sizes="196x196" href="/favicon.png">
        <link rel="apple-touch-icon" sizes="152x152" href="/favicon.png">
        <link rel="stylesheet" href="/css/style.css">
    </head>
    <body>
            <h2> LightShowPi Web Controls </h2>
            <h3> Tools </h3>

            <form method="post" action="web_controls.cgi">
                <input id="playlist" type="submit" value="Back">
            </form>

            <form method="post" action="tools.cgi">
                <input type="hidden" name="message" value="Reboot"/>
                <input id="playlist" type="submit" value="Reboot">
            </form>

            <form method="post" action="tools.cgi" onsubmit="return confirm('Really Shutdown?');">
                <input type="hidden" name="message" value="Shutdown"/>
                <input id="playlist" type="submit" value="Shutdown">
            </form>

     
""") 


print ('<table class="centered-content">')
for channel in range(cm.hardware.gpio_len):
    channel = channel + 1
    print ('<tr>')
    print ('<td>Channel ' + str(channel) + '</td>')
    print ('<td id="onoff"><form method="post" action="tools.cgi?channelon=' + str(channel) + '">')
    print ('<input id="channelonoff" type="submit" name="itemon' + str(channel) + '" value="On">')
    print ('</form></td>')
    print ('<td id="onoff"><form method="post" action="tools.cgi?channeloff=' + str(channel) + '">')
    print ('<input id="channelonoff" type="submit" name="itemoff' + str(channel) + '" value="Off">')
    print ('</form><td>')
    print ('</tr>')

print ('</table>')


print ("</body></html>")
