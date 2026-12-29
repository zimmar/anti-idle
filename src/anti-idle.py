import os
import random
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
from pynput.keyboard import Controller


class KeystrokeSimulatorApp:

  def __init__(self, root):
    self.root = root
    self.root.title("Bildschirmschoner-Blocker")
    self.root.geometry("430x460")
    self.root.resizable(False, False)

    self.is_running = False
    self.worker_thread = None
    self.keyboard = Controller()

    # Pfad für die Dummy-Datei im aktuellen Verzeichnis
    self.dummy_file = os.path.join(os.getcwd(), "dummy_log.txt")
    self.max_size_bytes = 10 * 1024  # 10 KByte (10.240 Bytes)

    # Aufräum-Funktion beim Schließen (Klick auf X)
    self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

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

    # 3. Internes Empfängerfeld (ersetzt Notepad)
    tk.Label(
        root,
        text="Empfänger-Feld (fängt die Tastenanschläge ab):",
        font=("Arial", 8),
        fg="gray",
    ).pack(pady=(5, 2))
    self.receiver_entry = tk.Entry(
        root, width=46, font=("Consolas", 9), bg="#f4f4f4", fg="#333333"
    )
    self.receiver_entry.pack(padx=15)
    # Event binden: Jedes fertige Wort (Leerzeichen) wird in die Datei geschrieben
    self.receiver_entry.bind("<space>", self.on_word_received)

    # 4. Status & Start/Stop Button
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

  def load_dictionary(self):
    file_path = filedialog.askopenfilename(filetypes=[("Textdateien", "*.txt")])
    if file_path:
      try:
        with open(file_path, "r", encoding="utf-8") as file:
          content = file.read()
          self.dict_text.delete("1.0", tk.END)
          self.dict_text.insert(tk.END, content)
      except Exception as e:
        messagebox.showerror("Fehler", f"Datei konnte nicht geladen werden:\n{e}")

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
        if self.min_sec < 0.1 or self.max_sec < self.min_sec:
          raise ValueError
      except ValueError:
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

      # Dummy-Datei vorbereiten & Fokus auf das interne Empfängerfeld setzen
      self.reset_dummy_file()
      self.receiver_entry.delete(0, tk.END)
      self.receiver_entry.focus_set()

      # Thread starten
      self.worker_thread = threading.Thread(
          target=self.simulation_loop, daemon=True
      )
      self.worker_thread.start()
    else:
      # Stoppen & UI freigeben
      self.is_running = False
      self.toggle_btn.config(text="AN / START", bg="#4CAF50")
      self.status_label.config(text="Status: Gestoppt", fg="red")
      self.dict_text.config(state=tk.NORMAL)
      self.min_entry.config(state=tk.NORMAL)
      self.max_entry.config(state=tk.NORMAL)

  def on_word_received(self, event):
    """Wird ausgelöst, sobald ein Wort inkl. Leerzeichen im Empfängerfeld gelandet ist."""
    typed_word = self.receiver_entry.get().strip()
    if typed_word:
      self.manage_dummy_file(typed_word)
    # Empfängerfeld direkt wieder leeren, damit es nicht überläuft
    self.receiver_entry.delete(0, tk.END)
    return "break"  # Verhindert, dass das Leerzeichen selbst stehen bleibt

  def reset_dummy_file(self):
    try:
      with open(self.dummy_file, "w", encoding="utf-8") as f:
        f.write("")
    except Exception:
      pass

  def manage_dummy_file(self, word):
    """Schreibt das abgefangene Wort in die Datei und prüft das 10-KB-Limit."""
    try:
      if (
          os.path.exists(self.dummy_file)
          and os.path.getsize(self.dummy_file) >= self.max_size_bytes
      ):
        # Datei überschreiben, wenn >= 10 KB
        with open(self.dummy_file, "w", encoding="utf-8") as f:
          f.write(word + " ")
      else:
        # Wort anhängen
        with open(self.dummy_file, "a", encoding="utf-8") as f:
          f.write(word + " ")
    except Exception:
      pass

  def simulation_loop(self):
    time.sleep(0.5)

    while self.is_running:
      word = random.choice(self.words)

      # Sicherstellen, dass das App-Fenster & Empfängerfeld den Fokus behalten,
      # falls der Nutzer nicht aktiv woanders arbeitet
      if self.root.focus_displayof() is not None:
        self.receiver_entry.focus_set()

      # Echte Tastenanschläge inkl. Umlaute senden
      for char in word + " ":
        if not self.is_running:
          break
        self.keyboard.type(char)
        time.sleep(0.04)

      # Zufällige Wartezeit aus dem gewählten Intervall
      wait_time = random.uniform(self.min_sec, self.max_sec)
      elapsed = 0.0
      while elapsed < wait_time and self.is_running:
        time.sleep(0.1)
        elapsed += 0.1

  def on_closing(self):
    """Löscht die Dummy-Datei sauber beim Beenden der App."""
    self.is_running = False
    time.sleep(0.2)

    if os.path.exists(self.dummy_file):
      try:
        os.remove(self.dummy_file)
      except Exception:
        pass

    self.root.destroy()


if __name__ == "__main__":
  root = tk.Tk()
  app = KeystrokeSimulatorApp(root)
  root.mainloop()

