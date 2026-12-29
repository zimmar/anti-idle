import os
import random
import threading
import math
import ctypes
import tkinter as tk
from tkinter import filedialog, messagebox
from pynput.keyboard import Controller


class KeystrokeSimulatorApp:

  def __init__(self, root: tk.Tk):
    self.root = root
    self.root.title("Bildschirmschoner-Blocker")
    self.root.geometry("430x460")
    self.root.resizable(False, False)
    self.root.after(0, self.disable_minimize_button)

    self.is_running = False
    self.worker_thread = None
    self.stop_event = threading.Event()
    self.keyboard = Controller()

    # Pfad für die Dummy-Datei im aktuellen Verzeichnis
    self.dummy_file = os.path.join(os.getcwd(), "dummy_log.txt")
    self.max_size_bytes = 10 * 1024  # 10 KByte (10.240 Bytes)

    # Aufräum-Funktion beim Schließen (Klick auf X)
    self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    self.root.bind("<Map>", self.on_window_map)

    # --- GUI Elemente ---

    # 1. Wörterbuch-Bereich
    tk.Label(
        root,
        text="Wörterbuch (ein Wort pro Zeile):",
        font=("Arial", 10, "bold"),
    ).pack(pady=(10, 5))

    self.dict_text = tk.Text(root, height=8, width=46, font=("Consolas", 10))
    self.dict_text.pack(padx=15)

    default_words = (
        "Hallo\nÜbung\nÄnderung\nGröße\nSystem\nAktiv\nBüro\nPrüfung\nStraße\nLösung"
    )
    self.dict_text.insert(tk.END, default_words)

    self.load_btn = tk.Button(
        root, text="Wörterbuch aus .txt laden", command=self.load_dictionary
    )
    self.load_btn.pack(pady=5)

    # 2. Zeitspanne-Einstellungen (Min / Max Sekunden)
    time_frame = tk.Frame(root)
    time_frame.pack(pady=8)

    tk.Label(
        time_frame, text="Intervall (Sekunden):  Min:", font=("Arial", 9)
    ).pack(side=tk.LEFT)
    self.min_sec_var = tk.StringVar(value="1")
    self.min_entry = tk.Entry(
        time_frame, textvariable=self.min_sec_var, width=5, justify="center"
    )
    self.min_entry.pack(side=tk.LEFT, padx=(2, 10))

    tk.Label(time_frame, text="Max:", font=("Arial", 9)).pack(side=tk.LEFT)
    self.max_sec_var = tk.StringVar(value="10")
    self.max_entry = tk.Entry(
        time_frame, textvariable=self.max_sec_var, width=5, justify="center"
    )
    self.max_entry.pack(side=tk.LEFT, padx=2)

    # 3. Interne Vorschau
    tk.Label(
        root,
        text="Interne Vorschau (optional):",
        font=("Arial", 8),
        fg="gray",
    ).pack(pady=(5, 2))
    self.receiver_entry = tk.Entry(
        root, width=46, font=("Consolas", 9), bg="#f4f4f4", fg="#333333"
    )
    self.receiver_entry.pack(padx=15)

    # 4. Status, Start/Stop und Hintergrund-Button
    self.status_label = tk.Label(
        root, text="Status: Gestoppt", fg="red", font=("Arial", 10, "bold")
    )
    self.status_label.pack(pady=(12, 5))

    self.toggle_btn = tk.Button(
        root,
        text="AN / START",
        bg="#4CAF50",
        fg="white",
        font=("Arial", 12, "bold"),
        width=20,
        command=self.toggle_simulation,
    )
    self.toggle_btn.pack(pady=5)

    self.background_btn = tk.Button(
        root,
        text="IN DEN HINTERGRUND",
        bg="#607D8B",
        fg="white",
        font=("Arial", 10, "bold"),
        width=20,
        command=self.send_to_background,
    )
    self.background_btn.pack(pady=(0, 8))

  def load_dictionary(self):
    file_path = filedialog.askopenfilename(filetypes=[("Textdateien", "*.txt")])
    if file_path:
      try:
        with open(file_path, "r", encoding="utf-8") as file:
          content = file.read()
          self.dict_text.delete("1.0", tk.END)
          self.dict_text.insert(tk.END, content)
      except (OSError, UnicodeError) as e:
        messagebox.showerror("Fehler", f"Datei konnte nicht geladen werden:\n{e}")
  
  def disable_minimize_button(self):
    # Deaktiviert die Minimieren-Schaltfläche des Fensters (nur Windows)
    if os.name != "nt":
      return

    self.root.update_idletasks()
    GWL_STYLE = -16
    WS_MINIMIZEBOX = 0x00020000
    SC_MINIMIZE = 0xF020
    MF_BYCOMMAND = 0x00000000
    MF_DISABLED = 0x00000002
    MF_GRAYED = 0x00000001
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_NOZORDER = 0x0004
    SWP_FRAMECHANGED = 0x0020

    hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
    if hwnd == 0:
      hwnd = self.root.winfo_id()

    style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_STYLE)
    style_without_minimize = style & ~WS_MINIMIZEBOX
    ctypes.windll.user32.SetWindowLongW(hwnd, GWL_STYLE, style_without_minimize)

    system_menu = ctypes.windll.user32.GetSystemMenu(hwnd, False)
    if system_menu:
      ctypes.windll.user32.EnableMenuItem(
          system_menu, SC_MINIMIZE, MF_BYCOMMAND | MF_DISABLED | MF_GRAYED
      )

    ctypes.windll.user32.SetWindowPos(
        hwnd,
        0,
        0,
        0,
        0,
        0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED,
    )

  def on_window_map(self, event: tk.Event):
    self.root.after(0, self.disable_minimize_button)

  def send_to_background(self):
    self.root.iconify()

  def toggle_simulation(self):
    if not self.is_running:
      # Wörter prüfen
      raw_text = self.dict_text.get("1.0", tk.END).strip()
      self.words = [w.strip() for w in raw_text.splitlines() if w.strip()]
      if not self.words:
        messagebox.showwarning(
            "Warnung", "Bitte gib mindestens ein Wort in das Wörterbuch ein!"
        )
        return

      # Zeitspanne prüfen
      try:
        self.min_sec = float(self.min_sec_var.get().replace(",", "."))
        self.max_sec = float(self.max_sec_var.get().replace(",", "."))
        if (
            not math.isfinite(self.min_sec)
            or not math.isfinite(self.max_sec)
            or self.min_sec < 0.1
            or self.max_sec < self.min_sec
        ):
          raise ValueError
      except (TypeError, ValueError):
        messagebox.showwarning(
            "Warnung",
            "Bitte gültige Zahlen für das Intervall eingeben (Min >= 0.1, Max >="
            " Min).",
        )
        return

      # UI sperren & Status ändern
      self.is_running = True
      self.toggle_btn.config(text="AUS / STOP", bg="#f44336")
      self.status_label.config(text="Status: Läuft...", fg="green")
      self.dict_text.config(state=tk.DISABLED)
      self.min_entry.config(state=tk.DISABLED)
      self.max_entry.config(state=tk.DISABLED)

      # Dummy-Datei vorbereiten & interne Vorschau zurücksetzen
      if not self.reset_dummy_file():
        self.toggle_btn.config(text="AN / START", bg="#4CAF50")
        self.status_label.config(text="Status: Gestoppt", fg="red")
        self.dict_text.config(state=tk.NORMAL)
        self.min_entry.config(state=tk.NORMAL)
        self.max_entry.config(state=tk.NORMAL)
        self.is_running = False
        return

      self.receiver_entry.delete(0, tk.END)

      # Thread starten
      self.stop_event = threading.Event()
      self.worker_thread = threading.Thread(
          target=self.simulation_loop,
          args=(self.stop_event,),
          daemon=True,
      )
      self.worker_thread.start()
    else:
      # Stoppen & UI freigeben
      self.is_running = False
      self.stop_event.set()
      if self.worker_thread is not None and self.worker_thread.is_alive():
        self.worker_thread.join(timeout=1.0)
      self.toggle_btn.config(text="AN / START", bg="#4CAF50")
      self.status_label.config(text="Status: Gestoppt", fg="red")
      self.dict_text.config(state=tk.NORMAL)
      self.min_entry.config(state=tk.NORMAL)
      self.max_entry.config(state=tk.NORMAL)

  def show_error(self, title, message):
    if threading.current_thread() is threading.main_thread():
      messagebox.showerror(title, message)
      return
    self.root.after(0, lambda: messagebox.showerror(title, message))

  def update_preview_word(self, word):
    self.root.after(0, lambda w=word: self._set_preview_word(w))

  def _set_preview_word(self, word):
    try:
      if not self.root.winfo_exists():
        return
      self.receiver_entry.delete(0, tk.END)
      self.receiver_entry.insert(0, word)
    except tk.TclError:
      return

  def reset_dummy_file(self):
    try:
      with open(self.dummy_file, "w", encoding="utf-8") as f:
        f.write("")
      return True
    except OSError as exc:
      messagebox.showerror(
          "Fehler",
          f"Die Dummy-Datei konnte nicht erstellt werden:\n{exc}",
      )
      return False

  def manage_dummy_file(self, word):
    """Schreibt das gesendete Wort in die Datei und prüft das 10-KB-Limit."""
    try:
      word_with_separator = word + " "
      word_size = len(word_with_separator.encode("utf-8"))
      current_size = (
          os.path.getsize(self.dummy_file)
          if os.path.exists(self.dummy_file)
          else 0
      )
      if current_size + word_size >= self.max_size_bytes:
        # Datei überschreiben, wenn >= 10 KB
        with open(self.dummy_file, "w", encoding="utf-8") as f:
          f.write(word_with_separator)
      else:
        # Wort anhängen
        with open(self.dummy_file, "a", encoding="utf-8") as f:
          f.write(word_with_separator)
    except OSError as exc:
      self.show_error(
          "Fehler",
          f"Das Wort konnte nicht in die Dummy-Datei geschrieben werden:\n{exc}",
      )

  def simulation_loop(self, stop_event):
    stop_event.wait(0.5)

    while not stop_event.is_set():
      word = random.choice(self.words)

      # Echte Tastenanschläge inkl. Umlaute senden
      for char in word + " ":
        if stop_event.is_set():
          break
        self.keyboard.type(char)
        stop_event.wait(0.04)
      if stop_event.is_set():
        break

      self.update_preview_word(word)
      self.manage_dummy_file(word)

      # Zufällige Wartezeit aus dem gewählten Intervall
      wait_time = random.uniform(self.min_sec, self.max_sec)
      stop_event.wait(wait_time)

  def on_closing(self):
    """Löscht die Dummy-Datei sauber beim Beenden der App."""
    self.is_running = False
    self.stop_event.set()
    if self.worker_thread is not None and self.worker_thread.is_alive():
      self.worker_thread.join(timeout=1.0)

    if os.path.exists(self.dummy_file):
      try:
        os.remove(self.dummy_file)
      except OSError as exc:
        messagebox.showerror(
            "Fehler",
            f"Die Dummy-Datei konnte nicht gelöscht werden:\n{exc}",
        )

    self.root.destroy()


if __name__ == "__main__":
  root = tk.Tk()
  app = KeystrokeSimulatorApp(root)
  root.mainloop()

