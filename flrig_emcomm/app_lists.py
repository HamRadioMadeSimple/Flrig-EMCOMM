"""Lists: My List plus any number of named lists (e.g. a big imported list of
nets to browse), switched with the List box. Only one list is shown at a time: its tabs
sit in data["tabs"] while it is shown. On disk "tabs" is always My List and the
named lists are in "special_lists" ({id, name, tabs})."""
from tkinter import messagebox, simpledialog

from . import APP_NAME
from .stations import NORMAL_LIST, move_entries, new_id, save_data

NEW_LIST_ITEM = "+ New list\u2026"   # last line of the List box


class ListsMixin:
    def _init_lists(self):
        self.normal_tabs = self.data["tabs"]
        self.active_list = None  # None = My List, else a dict from special_lists

    # ---- which list is shown ----------------------------------------------------
    def list_names(self):
        return [NORMAL_LIST] + [L["name"] for L in self.data["special_lists"]]

    def cur_list_name(self):
        return self.active_list["name"] if self.active_list else NORMAL_LIST

    def _sync_lists(self):
        """data["tabs"] may have been replaced (e.g. tabs reordered): point the shown
        list at it again."""
        if self.active_list is None:
            self.normal_tabs = self.data["tabs"]
        else:
            self.active_list["tabs"] = self.data["tabs"]

    def _data_to_save(self):
        """The data as stored on disk: "tabs" is always My List."""
        self._sync_lists()
        if self.active_list is None:
            return self.data
        return dict(self.data, tabs=self.normal_tabs)

    def _persist(self):
        try:
            save_data(self._data_to_save())
        except OSError as ex:
            messagebox.showerror(APP_NAME, f"Could not save list:\n{ex}")

    def on_list_box(self):
        """The List box: show the chosen list, or make a new one."""
        if self.list_var.get() == NEW_LIST_ITEM:
            self.list_var.set(self.cur_list_name())   # stay put if New list is cancelled
            self.new_list()
        else:
            self.switch_list(self.list_var.get())

    def switch_list(self, name):
        self._sync_lists()
        target = next((L for L in self.data["special_lists"] if L["name"] == name), None)
        if name != NORMAL_LIST and target is None:
            name = NORMAL_LIST
        self.active_list = target
        self.data["tabs"] = target["tabs"] if target else self.normal_tabs
        self.list_var.set(name)
        self._refresh_list_box()
        self._build_views(select=0 if not self.data["tabs"] else 1)
        n = sum(len(t["entries"]) for t in self.data["tabs"])
        self._set_status(f"Showing {name}: {n} station{'' if n == 1 else 's'}."
                         + ("" if target is None or n else "  Use Import… to fill it."))

    def _refresh_list_box(self):
        self.list_cb["values"] = self.list_names() + [NEW_LIST_ITEM]
        self.list_var.set(self.cur_list_name())
        self.list_lbl.configure(style="Key.TLabel" if self.active_list is None else "Special.TLabel")

    # ---- make, rename, delete -------------------------------------------------
    def _ask_list_name(self, title, initial=""):
        name = simpledialog.askstring(title, "List name:", initialvalue=initial, parent=self)
        name = (name or "").strip()
        if not name:
            return None
        if name.lower() in (n.lower() for n in self.list_names()) and name != initial:
            messagebox.showinfo(APP_NAME, f"There is already a list called {name}.", parent=self)
            return None
        return name

    def new_list(self):
        name = self._ask_list_name("New list")
        if not name:
            return
        self.data["special_lists"].append({"id": new_id(), "name": name, "tabs": []})
        self._persist()
        self.switch_list(name)
        if messagebox.askyesno(APP_NAME, f"The list {name} is empty.\n\nImport stations into it "
                               "now? (A CSV file, or a reply from an AI chat.)", parent=self):
            self.open_import()

    def rename_list(self):
        if self.active_list is None:
            messagebox.showinfo(APP_NAME, f"{NORMAL_LIST} keeps its name. Switch to one of "
                                "your other lists to rename it.", parent=self)
            return
        name = self._ask_list_name("Rename list", self.active_list["name"])
        if name and name != self.active_list["name"]:
            self.active_list["name"] = name
            self._persist()
            self._refresh_list_box()

    def delete_list(self):
        L = self.active_list
        if L is None:
            messagebox.showinfo(APP_NAME, f"{NORMAL_LIST} can't be deleted.", parent=self)
            return
        n = sum(len(t["entries"]) for t in self.data["tabs"])
        if not messagebox.askyesno(
                APP_NAME, f"Delete the list {L['name']} and its {n} station"
                f"{'' if n == 1 else 's'}?\n\n{NORMAL_LIST} is not touched.", parent=self):
            return
        self.data["special_lists"].remove(L)
        self.active_list = None
        self.data["tabs"] = self.normal_tabs
        self._persist()
        self.switch_list(NORMAL_LIST)
        self._set_status(f"Deleted the list {L['name']}.")

    # ---- move stations to My List ------------------------------------------
    def move_to_normal(self):
        if self.active_list is None:
            return
        ids = self.selected_ids()
        if not ids:
            self._set_status("Highlight the stations to move first.")
            return
        moved, already = move_entries(self.data["tabs"], ids, self.normal_tabs)
        self._persist()
        self.refresh_all()
        n = sum(moved.values())
        parts = []
        if n:
            parts.append(f"Moved {n} station{'' if n == 1 else 's'} to {NORMAL_LIST}: "
                         + ", ".join(f"{c} to {t}" for t, c in moved.items()))
        if already:
            parts.append(f"{already} already in {NORMAL_LIST}, left here")
        self._set_status("; ".join(parts) + ".")

    def _fill_lists_menu(self):
        """The Lists menu is rebuilt each time it opens, so it always shows every list."""
        m = self.lists_menu
        m.delete(0, "end")
        for name in self.list_names():
            m.add_radiobutton(label=name, value=name, variable=self.list_var,
                              command=lambda n=name: self.switch_list(n))
        m.add_separator()
        m.add_command(label="New list…", command=self.new_list)
        special = "normal" if self.active_list else "disabled"
        m.add_command(label="Rename this list…", command=self.rename_list, state=special)
        m.add_command(label="Delete this list…", command=self.delete_list, state=special)
        m.add_separator()
        m.add_command(label=f"Move highlighted stations to {NORMAL_LIST}",
                      command=self.move_to_normal, state=special)
