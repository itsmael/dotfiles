#!/usr/bin/env python3
"""Small GTK4 wallpaper picker for Hyprland and hyprpaper."""

import json
import subprocess
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk


WALLPAPER_DIR = Path.home() / ".config" / "bgs"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


class WallpaperPicker(Gtk.Application):
    def __init__(self):
        super().__init__(
            application_id="local.wallpaper.Picker",
            flags=Gio.ApplicationFlags.NON_UNIQUE,
        )
        self.window = None
        self.monitor_selector = None

    def do_activate(self):
        if self.window is not None:
            self.window.present()
            return

        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title("Choose Wallpaper")
        self.window.set_default_size(720, 440)
        self.window.set_resizable(False)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_top(18)
        root.set_margin_bottom(18)
        root.set_margin_start(18)
        root.set_margin_end(18)
        self.window.set_child(root)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        root.append(header)

        title = Gtk.Label(label="Wallpapers")
        title.set_halign(Gtk.Align.START)
        title.add_css_class("title-2")
        header.append(title)

        self.monitor_selector = Gtk.DropDown.new_from_strings([])
        self.monitor_selector.set_halign(Gtk.Align.END)
        self.monitor_selector.set_visible(False)
        header.append(self.monitor_selector)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        root.append(scrolled)

        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_homogeneous(True)
        flow.set_row_spacing(12)
        flow.set_column_spacing(12)
        flow.set_min_children_per_line(2)
        flow.set_max_children_per_line(5)
        scrolled.set_child(flow)

        wallpapers = sorted(
            path
            for path in WALLPAPER_DIR.iterdir()
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ) if WALLPAPER_DIR.is_dir() else []

        for wallpaper in wallpapers:
            flow.append(self.create_wallpaper_button(wallpaper))

        if not wallpapers:
            empty = Gtk.Label(label=f"No wallpapers found in {WALLPAPER_DIR}")
            empty.set_margin_top(32)
            empty.add_css_class("dim-label")
            flow.append(empty)

        self.populate_monitors()
        self.window.present()

    def create_wallpaper_button(self, wallpaper):
        button = Gtk.Button()
        button.set_tooltip_text(wallpaper.name)
        button.add_css_class("flat")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        picture = Gtk.Picture.new_for_filename(str(wallpaper))
        picture.set_content_fit(Gtk.ContentFit.COVER)
        picture.set_size_request(160, 105)
        picture.set_can_shrink(True)
        box.append(picture)

        label = Gtk.Label(label=wallpaper.name)
        label.set_ellipsize(3)
        box.append(label)

        button.set_child(box)
        button.connect("clicked", self.apply_wallpaper, wallpaper)
        return button

    def populate_monitors(self):
        try:
            result = subprocess.run(
                ["hyprctl", "monitors", "-j"],
                check=True,
                capture_output=True,
                text=True,
            )
            monitors = json.loads(result.stdout)
            names = [monitor["name"] for monitor in monitors]
        except (OSError, subprocess.CalledProcessError, json.JSONDecodeError, KeyError):
            names = []

        if not names:
            names = [""]

        self.monitor_selector.set_model(Gtk.StringList.new(names))
        self.monitor_selector.set_visible(len(names) > 1)

    def selected_monitor(self):
        item = self.monitor_selector.get_selected_item()
        return item.get_string() if item is not None else ""

    def apply_wallpaper(self, _button, wallpaper):
        path = str(wallpaper)
        monitor = self.selected_monitor()
        wallpaper_target = f"{monitor},{path}" if monitor else path

        try:
            subprocess.run(
                ["hyprctl", "hyprpaper", "wallpaper", wallpaper_target],
                check=True,
                capture_output=True,
                text=True,
            )
        except (OSError, subprocess.CalledProcessError) as error:
            message = getattr(error, "stderr", "") or str(error)
            self.show_error(message.strip() or "Could not apply wallpaper.")
            return

        self.quit()

    def show_error(self, message):
        dialog = Gtk.AlertDialog()
        dialog.set_message("Could not apply wallpaper")
        dialog.set_detail(message)
        dialog.show(self.window)


def main():
    return WallpaperPicker().run(None)


if __name__ == "__main__":
    raise SystemExit(main())
