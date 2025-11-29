import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import pyperclip
import threading
import time
import json
import os
from datetime import datetime

class ClipboardManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Python Clipboard Manager")
        self.root.geometry("600x500")
        self.root.configure(bg='#2b2b2b')
        
        # Clipboard data
        self.clipboard_items = []
        self.current_file = None
        self.last_clipboard_content = ""
        self.monitoring = True
        
        # Create styles for beautiful interface
        self.setup_styles()
        
        # Setup GUI
        self.setup_gui()
        
        # Start clipboard monitoring
        self.start_clipboard_monitor()
        
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors for dark theme
        style.configure('TFrame', background='#2b2b2b')
        style.configure('TLabel', background='#2b2b2b', foreground='white', font=('Arial', 10))
        style.configure('TButton', font=('Arial', 9), relief='raised')
        style.configure('Header.TLabel', font=('Arial', 12, 'bold'))
        
    def setup_gui(self):
        # Header
        header_frame = ttk.Frame(self.root)
        header_frame.pack(pady=10, padx=20, fill='x')
        
        ttk.Label(header_frame, text="📋 Python Clipboard Manager", style='Header.TLabel').pack()
        
        # File operations frame
        file_frame = ttk.Frame(self.root)
        file_frame.pack(pady=5, padx=20, fill='x')
        
        ttk.Button(file_frame, text="New File", command=self.new_file).pack(side='left', padx=5)
        ttk.Button(file_frame, text="Open File", command=self.open_file).pack(side='left', padx=5)
        ttk.Button(file_frame, text="Save File", command=self.save_file).pack(side='left', padx=5)
        
        # Current file label
        self.file_label = ttk.Label(file_frame, text="No active file - Click 'New File' to start")
        self.file_label.pack(side='right')
        
        # Search frame
        search_frame = ttk.Frame(self.root)
        search_frame.pack(pady=10, padx=20, fill='x')
        
        ttk.Label(search_frame, text="Search:").pack(side='left')
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side='left', padx=5)
        self.search_entry.bind('<KeyRelease>', self.search_items)
        
        # Clear button
        ttk.Button(search_frame, text="Clear All", command=self.clear_all).pack(side='left', padx=10)
        
        # Clipboard items frame with scrollbar
        main_frame = ttk.Frame(self.root)
        main_frame.pack(pady=10, padx=20, fill='both', expand=True)
        
        # Create a canvas with scrollbar
        self.canvas = tk.Canvas(main_frame, bg='#2b2b2b', highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready - Click 'New File' and start copying!")
        status_label = ttk.Label(self.root, textvariable=self.status_var, relief='sunken')
        status_label.pack(side='bottom', fill='x', padx=20, pady=5)
        
    def create_clipboard_item_widget(self, parent, item, display_index, actual_index):
        """Create a beautiful clipboard item widget with delete button"""
        item_frame = tk.Frame(parent, bg='#2b2b2b')
        item_frame.pack(fill='x', pady=2, padx=10)
        
        # Number label
        number_label = tk.Label(item_frame, text=f"{display_index}.", bg='#4CAF50', fg='white', 
                              font=('Arial', 10, 'bold'), width=3, relief='raised', bd=1)
        number_label.pack(side='left', padx=(0, 5))
        
        # Copy button (main content area)
        copy_btn = tk.Button(item_frame, 
                           text=f"{item['preview']} ({item['timestamp']})", 
                           command=lambda: self.copy_to_clipboard(item['content']),
                           bg='#4CAF50', fg='white', font=('Arial', 9), 
                           relief='raised', bd=2, padx=10, pady=5, anchor='w')
        copy_btn.pack(side='left', fill='x', expand=True)
        
        # Button frame for action buttons
        button_frame = tk.Frame(item_frame, bg='#2b2b2b')
        button_frame.pack(side='right', padx=(5, 0))
        
        # Expand button
        expand_btn = tk.Button(button_frame, text="📖", bg='#FF9800', fg='white',
                             font=('Arial', 8), relief='raised', bd=1, width=3,
                             command=lambda: self.show_full_content(item['content']))
        expand_btn.pack(side='left', padx=2)
        
        # Delete button
        delete_btn = tk.Button(button_frame, text="🗑️", bg='#f44336', fg='white',
                             font=('Arial', 8), relief='raised', bd=1, width=3,
                             command=lambda: self.delete_item(actual_index))
        delete_btn.pack(side='left', padx=2)
        
        return item_frame
        
    def start_clipboard_monitor(self):
        """Start monitoring clipboard in a separate thread"""
        def monitor():
            while self.monitoring:
                try:
                    # Only monitor if we have an active file
                    if self.current_file is not None:
                        current_content = pyperclip.paste()
                        if (current_content != self.last_clipboard_content and 
                            current_content.strip() and 
                            len(current_content) > 0):
                            
                            self.last_clipboard_content = current_content
                            # Use thread-safe GUI update
                            self.root.after(0, self.add_clipboard_item, current_content)
                            
                    time.sleep(1)  # Check every second
                except Exception as e:
                    print(f"Clipboard monitoring error: {e}")
                    time.sleep(2)
        
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        
    def add_clipboard_item(self, content):
        """Add a new clipboard item to the list"""
        # Check for duplicates (optional - you can remove this if you want all copies)
        if self.is_duplicate(content):
            self.status_var.set("Duplicate item ignored")
            return
            
        timestamp = datetime.now().strftime("%H:%M:%S")
        item = {
            'content': content,
            'timestamp': timestamp,
            'preview': self.get_preview(content)
        }
        
        self.clipboard_items.append(item)
        self.display_items()
        self.status_var.set(f"New item captured! Total: {len(self.clipboard_items)}")
        
    def is_duplicate(self, content):
        """Check if content already exists in clipboard items"""
        content_stripped = content.strip()
        for item in self.clipboard_items:
            if item['content'].strip() == content_stripped:
                return True
        return False
        
    def get_preview(self, content):
        """Create a preview of the content"""
        content = content.strip()
        # Remove extra whitespace and newlines for preview
        content = ' '.join(content.split())
        if len(content) > 50:
            return content[:50] + "..."
        return content
        
    def display_items(self, items=None):
        """Display clipboard items"""
        if items is None:
            items = self.clipboard_items
            
        # Clear current display
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        # Display items in reverse order (newest first)
        for i, item in enumerate(reversed(items), 1):
            # Calculate actual index in the original list
            actual_index = len(items) - i
            self.create_clipboard_item_widget(
                self.scrollable_frame, 
                item, 
                display_index=i,
                actual_index=actual_index
            )
            
    def delete_item(self, index):
        """Delete a specific clipboard item"""
        if 0 <= index < len(self.clipboard_items):
            deleted_content = self.clipboard_items[index]['content']
            self.clipboard_items.pop(index)
            self.display_items()
            self.status_var.set(f"Item deleted: {self.get_preview(deleted_content)}")
        
    def copy_to_clipboard(self, content):
        """Copy content back to clipboard"""
        pyperclip.copy(content)
        self.status_var.set("Content copied to clipboard!")
        
    def show_full_content(self, content):
        """Show full content in a new window"""
        popup = tk.Toplevel(self.root)
        popup.title("Full Content")
        popup.geometry("500x400")
        popup.configure(bg='#2b2b2b')
        
        text_area = scrolledtext.ScrolledText(popup, wrap=tk.WORD, width=60, height=20,
                                            bg='#1e1e1e', fg='white', insertbackground='white')
        text_area.pack(padx=10, pady=10, fill='both', expand=True)
        text_area.insert(tk.INSERT, content)
        text_area.config(state=tk.DISABLED)
        
        ttk.Button(popup, text="Close", command=popup.destroy).pack(pady=5)
        
    def search_items(self, event=None):
        """Search through clipboard items"""
        search_term = self.search_var.get().lower()
        if not search_term:
            self.display_items()
            return
            
        filtered_items = [item for item in self.clipboard_items 
                         if search_term in item['content'].lower() or 
                         search_term in item['preview'].lower()]
        self.display_items(filtered_items)
        
    def clear_all(self):
        """Clear all clipboard items"""
        if self.clipboard_items:
            if messagebox.askyesno("Clear All", "Are you sure you want to clear all items?"):
                self.clipboard_items = []
                self.display_items()
                self.status_var.set("All items cleared")
        
    def new_file(self):
        """Create a new clipboard file"""
        self.clipboard_items = []
        self.current_file = "new_clipboard"
        self.file_label.config(text="New file (unsaved)")
        self.display_items()
        self.status_var.set("New file created - Start copying with Ctrl+C!")
        
    def open_file(self):
        """Open a saved clipboard file"""
        try:
            filename = filedialog.askopenfilename(
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            if filename:
                with open(filename, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                
                # Fix for the JSON loading issue - validate and convert data
                self.clipboard_items = self.validate_loaded_data(loaded_data)
                
                self.current_file = filename
                self.file_label.config(text=f"File: {os.path.basename(filename)}")
                self.display_items()
                self.status_var.set(f"File loaded: {len(self.clipboard_items)} items")
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file: {e}")
            
    def validate_loaded_data(self, loaded_data):
        """Validate and fix loaded data to ensure correct format"""
        valid_items = []
        
        if isinstance(loaded_data, list):
            for item in loaded_data:
                if isinstance(item, dict) and 'content' in item and 'timestamp' in item:
                    # Valid item structure
                    valid_item = {
                        'content': item['content'],
                        'timestamp': item.get('timestamp', 'Unknown'),
                        'preview': self.get_preview(item['content'])
                    }
                    valid_items.append(valid_item)
                elif isinstance(item, str):
                    # Convert string items to proper format
                    valid_item = {
                        'content': item,
                        'timestamp': 'Imported',
                        'preview': self.get_preview(item)
                    }
                    valid_items.append(valid_item)
        elif isinstance(loaded_data, str):
            # Handle case where file contains just a string
            valid_item = {
                'content': loaded_data,
                'timestamp': 'Imported',
                'preview': self.get_preview(loaded_data)
            }
            valid_items.append(valid_item)
            
        return valid_items
            
    def save_file(self):
        """Save clipboard items to file"""
        try:
            if not self.clipboard_items:
                messagebox.showwarning("Warning", "No items to save!")
                return
                
            filename = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(self.clipboard_items, f, indent=2, ensure_ascii=False)
                self.current_file = filename
                self.file_label.config(text=f"File: {os.path.basename(filename)}")
                self.status_var.set(f"File saved: {len(self.clipboard_items)} items")
                messagebox.showinfo("Success", f"File saved successfully with {len(self.clipboard_items)} items!")
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")
            
    def on_closing(self):
        """Handle application closing"""
        self.monitoring = False
        self.root.destroy()

def main():
    root = tk.Tk()
    app = ClipboardManager(root)
    
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()