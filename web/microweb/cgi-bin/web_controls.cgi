#!/usr/bin/env python3

#
# Licensed under the BSD license.  See full license in LICENSE file.
# http://www.lightshowpi.org/
#
# Author: Ken B

import cgi
import html
import cgitb
import os, stat
import subprocess
import shlex
import sys

PYTHON = shlex.quote(sys.executable)  # same Python as the web server (the .venv)
import configparser
from time import sleep


cgitb.enable()  # for troubleshooting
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

form = cgi.FieldStorage()
message = form.getvalue("message", "")

HOME_DIR = os.getenv("SYNCHRONIZED_LIGHTS_HOME")
# The volume can't always be read (no mixer control, USB/HDMI-only audio);
# don't let that break the whole page.
try:
    volume = subprocess.check_output([HOME_DIR + '/bin/vol'], stderr=subprocess.DEVNULL).decode().strip()
    int(volume)
except (subprocess.CalledProcessError, OSError, ValueError):
    volume = "n/a"


state_file = HOME_DIR + '/web/microweb/config/webstate.cfg'
state = configparser.RawConfigParser()
state.read_file(open(state_file))
config_file = state.get('microweb','config')
if config_file:
    config_param = '--config=' + config_file + ' '
else:
    config_param = ''
    if os.path.isfile(HOME_DIR + '/config/overrides.cfg'):
        config_file = 'overrides.cfg'
    else:
        config_file = 'defaults.cfg'

cfg_file = HOME_DIR + '/config/' + config_file
cfg = configparser.RawConfigParser()
# overrides only hold the changed settings; read defaults.cfg first
cfg.read_file(open(HOME_DIR + '/config/defaults.cfg'))
cfg.read(cfg_file)
lightshowmode = cfg.get('lightshow','mode')
lightshowstc = cfg.get('lightshow','stream_command_string')

if lightshowmode == "stream-in" and lightshowstc == "pianobar":
    try:
        os.stat('/root/.config/pianobar/ctl')
    except OSError:
        os.system('mkfifo /root/.config/pianobar/ctl')

if message:
    if message == "Volume -" and volume != "n/a":
        if int(volume) - 5 < 0:
            volume = "0"
        else:
            volume = str(int(volume) - 5)
        os.system(HOME_DIR + '/bin/vol ' + volume)
    if message == "Volume +" and volume != "n/a":
        if int(volume) + 5 > 100:
            volume = "100"
        else:
            volume = str(int(volume) + 5)
        os.system(HOME_DIR + '/bin/vol ' + volume)
    if message == "On":
        os.system('pkill -f "[s]tart_music_and_lights|[p]lay_sms|[c]heck_sms" > /dev/null 2>&1')
        os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
        os.system(PYTHON + " ${SYNCHRONIZED_LIGHTS_HOME}/py/hardware_controller.py " + config_param + "--state=on")
    if message == "Off":
        os.system('pkill -f "[s]tart_music_and_lights|[p]lay_sms|[c]heck_sms" > /dev/null 2>&1')
        os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
        os.system(PYTHON + " ${SYNCHRONIZED_LIGHTS_HOME}/py/hardware_controller.py " + config_param + "--state=off")
        sleep(2)
    if message == "Next" and lightshowmode == "playlist":
        os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
        sleep(1)
    if message == "Next" and lightshowmode == "stream-in" and lightshowstc == "pianobar":
        os.system('echo -n "n" > /root/.config/pianobar/ctl')
        sleep(1)
    if message == "Start":
        os.system('pkill -f "[s]tart_music_and_lights|[p]lay_sms|[c]heck_sms" > /dev/null 2>&1')
        os.system('pkill -f "[s]ynchronized_lights.py|[h]ardware_controller.py" > /dev/null 2>&1')
        subprocess.Popen([os.path.expandvars("${SYNCHRONIZED_LIGHTS_HOME}/bin/play_sms")] + config_param.split(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        subprocess.Popen([os.path.expandvars("${SYNCHRONIZED_LIGHTS_HOME}/bin/check_sms")] + config_param.split(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        sleep(1)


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
    <body class="centered-wrapper">
            <h2> LightShowPi Web Controls </h2>

            <table class="centered-content">
            <tr><td>
            <form method="post" action="tools.cgi">
                <input id="tools" type="image" src="/toolsicon64.png" >
            </form>
            </td><td>
            <form method="post" action="settings.cgi">
                <input id="settings" type="image" src="/gearicon64.png" >
            </form>
            </td></tr>
            </table>

            <form method="post" action="schedule.cgi">
                <input id="playlist" type="submit" value="Schedule">
            </form>

            <div id="voldiv">
            <form method="post" action="web_controls.cgi">
                <input id="volDown" type="submit" name="message" value="Volume -">
""")

print ('<div id="volumediv" class="centered-content">' + volume + '</div>')

print ("""
                <input id="volUp" type="submit" name="message" value="Volume +">
            </form>
            </div>
""")
if lightshowmode == "playlist":
    print ("""
            <form method="post" action="playlist.cgi">
                <input id="playlist" type="submit" value="Playlist">
            </form>
""")
print ("""
            <form method="post" action="web_controls.cgi">
                <input type="hidden" name="message" value="On"/>
                <input id="on" type="submit" value="Lights ON">
            </form>
            
            <form method="post" action="web_controls.cgi">
                <input type="hidden" name="message" value="Off"/>
                <input id="off" type="submit" value="Lights OFF">
            </form>
""")

cmd = 'pgrep -f "python $SYNCHRONIZED_LIGHTS_HOME/py/synchronized_lights.py"'
if os.system(cmd) == 0:
    try:
        with open(HOME_DIR + '/logs/now_playing.txt') as f: now_playing = f.read()
    except IOError:
        now_playing = None
        pass
    print ("""
        <form method="post" action="web_controls.cgi">
            <input type="hidden" name="message" value="Next"/>
            <input id="next" type="submit" value="Play Next">
        </form>
""")
else:
    now_playing = None
    print ("""
        <form method="post" action="web_controls.cgi">
            <input type="hidden" name="message" value="Start"/>
            <input id="start" type="submit" value="START">
        </form>
""")

if message:
    print ("""<h2>Executed command: %s</h2>""" % html.escape(message))

if now_playing:
    print ("""<h3>%s<h3>""" % html.escape(now_playing))

print ("</body></html>")
