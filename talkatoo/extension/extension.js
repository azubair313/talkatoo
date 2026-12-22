import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';

const KEYCODE = 97; // KEY_RIGHTCTRL
const BUS_NAME = 'com.talkatoo.Daemon';
const BUS_PATH = '/com/talkatoo/Daemon';
const BUS_IFACE = 'com.talkatoo.Daemon';

function callDaemon(method) {
    GLib.spawn_command_line_async(
        `dbus-send --session --dest=${BUS_NAME} ${BUS_PATH} ${BUS_IFACE}.${method}`
    );
}

export default class TalkatooExtension {
    _pressId = 0;
    _releaseId = 0;

    enable() {
        this._pressId = global.display.connect('key-press-event',
            (_display, event) => this._onKeyPress(event));
        this._releaseId = global.display.connect('key-release-event',
            (_display, event) => this._onKeyRelease(event));
    }

    disable() {
        if (this._pressId)
            global.display.disconnect(this._pressId);
        if (this._releaseId)
            global.display.disconnect(this._releaseId);
        this._pressId = 0;
        this._releaseId = 0;
    }

    _onKeyPress(event) {
        if (event.get_keycode() === KEYCODE)
            callDaemon('StartRecording');
    }

    _onKeyRelease(event) {
        if (event.get_keycode() === KEYCODE)
            callDaemon('StopRecording');
    }
}
