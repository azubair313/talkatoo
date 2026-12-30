import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';

// Must match BUS_NAME / BUS_PATH in talkatoo/cli.py.
const BUS_NAME = 'com.talkatoo.Daemon2';
const BUS_PATH = '/com/talkatoo/Daemon';

// Daemon state -> icon. Any other state (idle, unknown) hides the indicator.
const LOOKS = {
    recording: {icon: 'audio-input-microphone-symbolic', style: 'color: #e01b24;'},
    transcribing: {icon: 'content-loading-symbolic', style: ''},
};

export default class TalkatooExtension extends Extension {
    enable() {
        this._cancellable = new Gio.Cancellable();
        this._generation = 0;

        this._icon = new St.Icon({style_class: 'system-status-icon'});
        this._indicator = new PanelMenu.Button(0.0, this.metadata.name, true);
        this._indicator.add_child(this._icon);
        this._indicator.hide();
        Main.panel.addToStatusArea(this.uuid, this._indicator);

        const bus = Gio.DBus.session;
        this._signalId = bus.signal_subscribe(
            BUS_NAME, BUS_NAME, 'StateChanged', BUS_PATH, null,
            Gio.DBusSignalFlags.NONE,
            (_conn, _sender, _path, _iface, _signal, params) => {
                this._generation++;
                this._setState(params.deepUnpack()[0]);
            });
        this._watchId = Gio.bus_watch_name(
            Gio.BusType.SESSION, BUS_NAME, Gio.BusNameWatcherFlags.NONE,
            () => this._fetchState(),
            () => this._setState('idle'));
    }

    disable() {
        this._cancellable?.cancel();
        this._cancellable = null;
        if (this._signalId)
            Gio.DBus.session.signal_unsubscribe(this._signalId);
        if (this._watchId)
            Gio.bus_unwatch_name(this._watchId);
        this._signalId = 0;
        this._watchId = 0;
        this._indicator?.destroy();
        this._indicator = null;
        this._icon = null;
    }

    // Daemon (re)appeared: read the current state once.
    _fetchState() {
        const generation = this._generation;
        Gio.DBus.session.call(
            BUS_NAME, BUS_PATH, 'org.freedesktop.DBus.Properties', 'Get',
            new GLib.Variant('(ss)', [BUS_NAME, 'State']),
            new GLib.VariantType('(v)'), Gio.DBusCallFlags.NONE, -1,
            this._cancellable,
            (bus, res) => {
                try {
                    const state = bus.call_finish(res).recursiveUnpack()[0];
                    // A signal that arrived meanwhile is newer than this reply.
                    if (generation === this._generation)
                        this._setState(state);
                } catch (e) {
                    if (generation === this._generation &&
                        !e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        this._setState('idle');
                }
            });
    }

    _setState(state) {
        if (!this._indicator)
            return;
        const look = LOOKS[state];
        if (!look) {
            this._indicator.hide();
            return;
        }
        this._icon.icon_name = look.icon;
        this._icon.style = look.style;
        this._indicator.show();
    }
}
