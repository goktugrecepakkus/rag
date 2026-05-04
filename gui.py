import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import ollama_agent

class AgentGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Ophanim Finans AI - Windows Agent")
        self.root.geometry("650x700")
        
        # Chat display
        self.chat_display = scrolledtext.ScrolledText(root, wrap=tk.WORD, state='disabled', font=("Helvetica", 11))
        self.chat_display.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        self.chat_display.tag_config("bold", font=("Helvetica", 11, "bold"))
        self.chat_display.tag_config("system", foreground="grey")
        self.chat_display.tag_config("agent", foreground="#007ACC")
        
        # Input frame
        input_frame = tk.Frame(root)
        input_frame.pack(padx=10, pady=(0, 10), fill=tk.X)
        
        self.input_field = tk.Entry(input_frame, font=("Helvetica", 12))
        self.input_field.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.input_field.bind("<Return>", self.send_message)
        
        self.send_button = tk.Button(input_frame, text="Send", width=10, command=self.send_message, bg="#007ACC", fg="white", font=("Helvetica", 10, "bold"))
        self.send_button.pack(side=tk.RIGHT)
        
        # Initialize agent state
        self.conversation_history = []
        
        # Override confirmation callback for ollama_agent
        ollama_agent.CONFIRM_CALLBACK = self.gui_confirm
        
        self.append_message("System", "Welcome to the Windows AI Agent (FinTech Edition)!\nType your request below to begin.", tag="system")
        
    def gui_confirm(self, action_desc: str) -> bool:
        """GUI prompt for user approval of risky actions."""
        # Using an event to wait for the user's response from the main thread
        result = [False]
        event = threading.Event()
        
        def show_dialog():
            res = messagebox.askyesno("Security Warning", f"The agent wants to {action_desc}.\n\nDo you allow this action?", parent=self.root)
            result[0] = res
            event.set()
            
        self.root.after(0, show_dialog)
        event.wait()
        return result[0]

    def append_message(self, sender: str, message: str, tag: str = None):
        self.chat_display.config(state='normal')
        
        # Insert sender name in bold
        self.chat_display.insert(tk.END, f"{sender}: ", "bold")
        
        # Insert message with optional tag
        if tag:
            self.chat_display.insert(tk.END, f"{message}\n\n", tag)
        else:
            self.chat_display.insert(tk.END, f"{message}\n\n")
            
        self.chat_display.see(tk.END)
        self.chat_display.config(state='disabled')
        
    def send_message(self, event=None):
        user_text = self.input_field.get().strip()
        if not user_text:
            return
            
        self.input_field.delete(0, tk.END)
        self.append_message("You", user_text)
        
        self.send_button.config(state=tk.DISABLED)
        self.append_message("System", "Agent is thinking...", tag="system")
        
        # Run agent in background thread to keep UI responsive
        threading.Thread(target=self.run_agent, args=(user_text,), daemon=True).start()
        
    def run_agent(self, user_text):
        try:
            reply = ollama_agent.ask_agent(user_text, self.conversation_history)
            
            # Use root.after to update the UI from the background thread safely
            self.root.after(0, lambda: self.append_message("Agent", reply, tag="agent"))
        except Exception as e:
            self.root.after(0, lambda e=e: self.append_message("System", f"Error: {e}", tag="system"))
        finally:
            self.root.after(0, lambda: self.send_button.config(state=tk.NORMAL))

if __name__ == "__main__":
    root = tk.Tk()
    app = AgentGUI(root)
    root.mainloop()
