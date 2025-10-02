# FAQ Bot with Typing Animation and Voice-to-Text
# Features: GUI (tkinter), JSON FAQ, Speech-to-Text, Text-to-Speech, Theme Toggle, Export Chat, Typing Animation, FAQ Editor

import difflib
import json
import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog
import speech_recognition as sr
import pyttsx3
import threading
import time
import os

class FAQBot:
    def __init__(self, faq_file=None):
        # Automatically get path of faq_data.json relative to the script
        if faq_file is None:
            base_path = os.path.dirname(os.path.abspath(__file__))
            faq_file = os.path.join(base_path, 'faq_data.json')
        self.faq_file = faq_file
        self.faq_data = self.load_faq(self.faq_file)

    def load_faq(self, file_path):
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            messagebox.showerror("Error", "FAQ file not found!")
            return {}

    def save_faq(self):
        with open(self.faq_file, 'w') as f:
            json.dump(self.faq_data, f, indent=4)

    def get_response(self, user_input):
        user_input = user_input.lower().strip()

        # First, try to find the best direct match
        best_match = difflib.get_close_matches(user_input, self.faq_data.keys(), n=1, cutoff=0.7)
        if best_match:
            return self.faq_data[best_match[0]]

        # If not, suggest related questions
        related = [q for q in self.faq_data if user_input in q.lower()]
        if related:
            suggestions = "\n• " + "\n• ".join(related)
            return f"I found multiple questions related to '{user_input}':{suggestions}\nPlease rephrase your question exactly or pick one."

        return "Sorry, I don't have information on that. Please contact your course coordinator."

    # ✅ FIXED: Run pyttsx3 in a separate thread to prevent freeze
    def speak(self, text):
        def task():
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        threading.Thread(target=task, daemon=True).start()

    def listen(self):
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            print("Listening...")
            audio = recognizer.listen(source)
        try:
            return recognizer.recognize_google(audio)
        except sr.UnknownValueError:
            return "Sorry, I could not understand."
        except sr.RequestError:
            return "Speech recognition service failed."

    def type_text(self, widget, prefix, text, delay=0.03):
        widget.insert(tk.END, prefix)
        for char in text:
            widget.insert(tk.END, char)
            widget.update_idletasks()
            time.sleep(delay)
        widget.insert(tk.END, "\n\n")
        widget.see(tk.END)

    def gui_chat(self):
        def get_user_input():
            user_input = entry.get()
            if user_input:
                chat_log.insert(tk.END, f"You: {user_input}\n")
                response = self.get_response(user_input)
                self.respond_smoothly(response)
                entry.delete(0, tk.END)

        def use_voice():
            chat_log.insert(tk.END, "Listening...\n")
            def listen_and_respond():
                user_input = self.listen()
                chat_log.insert(tk.END, f"You (Voice): {user_input}\n")
                response = self.get_response(user_input)
                self.respond_smoothly(response)
            threading.Thread(target=listen_and_respond).start()

        def toggle_theme():
            nonlocal is_dark_mode
            is_dark_mode = not is_dark_mode
            apply_theme()

        def apply_theme():
            bg = '#2c2c2c' if is_dark_mode else 'white'
            fg = 'white' if is_dark_mode else 'black'
            chat_log.config(bg=bg, fg=fg, insertbackground=fg)
            entry.config(bg=bg, fg=fg, insertbackground=fg)
            window.config(bg=bg)

        def export_chat():
            file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
            if file_path:
                with open(file_path, 'w') as f:
                    f.write(chat_log.get(1.0, tk.END))
                messagebox.showinfo("Exported", "Chat successfully exported!")

        def edit_faq():
            edit_win = tk.Toplevel(window)
            edit_win.title("Edit FAQs")

            listbox = tk.Listbox(edit_win, width=80)
            listbox.pack(padx=10, pady=10)

            for q in self.faq_data:
                listbox.insert(tk.END, q)

            def add_faq():
                q = simpledialog.askstring("New Question", "Enter the new question:", parent=edit_win)
                a = simpledialog.askstring("New Answer", "Enter the answer:", parent=edit_win)
                if q and a:
                    self.faq_data[q] = a
                    self.save_faq()
                    listbox.insert(tk.END, q)
                    messagebox.showinfo("Added", "FAQ added successfully.")

            def delete_faq():
                sel = listbox.curselection()
                if sel:
                    q = listbox.get(sel)
                    if messagebox.askyesno("Confirm", f"Delete '{q}'?"):
                        del self.faq_data[q]
                        self.save_faq()
                        listbox.delete(sel)

            def update_faq():
                sel = listbox.curselection()
                if sel:
                    q = listbox.get(sel)
                    new_a = simpledialog.askstring("Edit Answer", f"Update answer for: {q}", initialvalue=self.faq_data[q], parent=edit_win)
                    if new_a:
                        self.faq_data[q] = new_a
                        self.save_faq()
                        messagebox.showinfo("Updated", "FAQ updated successfully.")

            btn_frame = tk.Frame(edit_win)
            btn_frame.pack(pady=5)
            tk.Button(btn_frame, text="Add", command=add_faq).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="Update", command=update_faq).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="Delete", command=delete_faq).pack(side=tk.LEFT, padx=5)

        def on_enter_pressed(event):
            get_user_input()

        # ✅ FIXED respond_smoothly: runs typing + speaking in a separate thread
        def respond_smoothly(response):
            def task():
                self.type_text(chat_log, "Bot: ", response)
                self.speak(response)
            threading.Thread(target=task, daemon=True).start()

        self.respond_smoothly = respond_smoothly

        window = tk.Tk()
        window.title("FAQ Bot")
        is_dark_mode = True

        chat_log = tk.Text(window, width=100, height=25, wrap=tk.WORD)
        chat_log.pack(padx=10, pady=(10, 0))

        entry_frame = tk.Frame(window)
        entry_frame.pack(pady=5)
        entry = tk.Entry(entry_frame, width=70)
        entry.pack(side=tk.LEFT, padx=(0, 5))
        entry.bind('<Return>', on_enter_pressed)
        send_button = tk.Button(entry_frame, text="Send", command=get_user_input)
        send_button.pack(side=tk.LEFT)
        voice_button = tk.Button(entry_frame, text="🎤 Speak", command=use_voice)
        voice_button.pack(side=tk.LEFT, padx=5)

        bottom_frame = tk.Frame(window)
        bottom_frame.pack(pady=10)
        toggle_button = tk.Button(bottom_frame, text="Toggle Dark/Light Mode", command=toggle_theme)
        toggle_button.pack(side=tk.LEFT, padx=10)
        export_button = tk.Button(bottom_frame, text="Export Chat", command=export_chat)
        export_button.pack(side=tk.LEFT)
        edit_button = tk.Button(bottom_frame, text="Edit FAQs", command=edit_faq)
        edit_button.pack(side=tk.LEFT, padx=10)

        apply_theme()
        window.mainloop()


# ----------- DEMO USAGE -----------
if __name__ == "__main__":
    bot = FAQBot()
    bot.gui_chat()
