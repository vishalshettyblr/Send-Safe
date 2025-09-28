import mysql.connector
from tkinter import *
from tkinter import filedialog, messagebox
from tkinter import ttk
import socket
import os
import threading

def connect_db():
    try:
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='Prajwal@2004',
            database='send_safe'
        )
        return conn
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Error: {err}")
        return None

class MainWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("SendSafe")
        self.root.geometry("450x560+500+200")
        self.root.configure(bg="#f4fdfe")
        self.root.resizable(False, False)
        self.send_window = None
        self.receive_window = None
        self.history_window = None
        self.setup_ui()

    def setup_ui(self):
        try:
            self.image_icon = PhotoImage(file="Image/icon.png")
            self.background_img = PhotoImage(file="Image/background.png")
            self.send_img = PhotoImage(file="Image/send.png")
            self.receive_img = PhotoImage(file="Image/receive.png")
            self.root.iconphoto(False, self.image_icon)
        except TclError as e:
            messagebox.showerror("Image Error", f"Could not load an image. Make sure the 'Image' folder and all .png files exist.\nError: {e}")
            self.root.destroy()
            return

        Label(self.root, image=self.background_img).place(x=-2, y=323)
        Label(self.root, text="File Transfer", font=('Acumin Variable Concept', 20, 'bold'), bg="#f4fdfe").place(x=20, y=30)
        Frame(self.root, width=400, height=2, bg="#f3f5f6").place(x=25, y=80)
        Button(self.root, image=self.send_img, bg="#f4fdfe", bd=0, command=self.open_send_window).place(x=50, y=100)
        Button(self.root, image=self.receive_img, bg="#f4fdfe", bd=0, command=self.open_receive_window).place(x=300, y=120)
        Button(self.root, text="History", width=10, height=2, font='arial 12 bold', bg="#9C27B0", fg="#fff", command=self.open_history_window).place(x=300, y=20)
        Label(self.root, text="Send", font=('Acumin Variable Concept', 17, 'bold'), bg="#f4fdfe").place(x=65, y=200)
        Label(self.root, text="Receive", font=('Acumin Variable Concept', 17, 'bold'), bg="#f4fdfe").place(x=300, y=220)

    def open_send_window(self):
        if self.send_window is None or not self.send_window.winfo_exists():
            self.send_window = SendWindow(self.root)
        self.send_window.lift()

    def open_receive_window(self):
        if self.receive_window is None or not self.receive_window.winfo_exists():
            self.receive_window = ReceiveWindow(self.root)
        self.receive_window.lift()

    def open_history_window(self):
        if self.history_window is None or not self.history_window.winfo_exists():
            self.history_window = HistoryWindow(self.root)
        self.history_window.lift()

class SendWindow(Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Send")
        self.geometry("450x560+500+200")
        self.configure(bg="#f4fdfe")
        self.resizable(False, False)
        self.filename = None
        self.host_ip = socket.gethostbyname(socket.gethostname())
        self.setup_ui()
    
    def setup_ui(self):
        try:
            self.sender_bg = PhotoImage(file="Image/sender.png")
            self.id_bg = PhotoImage(file="Image/id.png")
            self.send_icon = PhotoImage(file="Image/send.png")
            self.iconphoto(False, self.send_icon)
        except TclError as e:
            messagebox.showerror("Image Error", f"Could not load an image for Send window.\nError: {e}", parent=self)
            self.destroy()
            return
        
        Label(self, image=self.sender_bg).place(x=0, y=0)
        Label(self, image=self.id_bg).place(x=100, y=260)
        Label(self, text=f'ID: {self.host_ip}', fg='black', bg='#f4fdfe', font=('arial', 12)).place(x=140, y=290)
        self.selected_file_label = Label(self, text="No file selected", bg="#f4fdfe", fg="black", font=('arial', 12))
        self.selected_file_label.place(x=120, y=210)
        Button(self, text="+ Select File", width=15, height=2, font='arial 12 bold', bg="#fff", fg="#000", command=self.select_file).place(x=160, y=150)
        Button(self, text="SEND", width=10, height=2, font='arial 12 bold', bg='#000', fg="#fff", command=self.start_sender_thread).place(x=300, y=150)

    def select_file(self):
        self.filename = filedialog.askopenfilename(initialdir=os.getcwd(), title='Select File', filetypes=(('All files', '.*'),))
        if self.filename:
            self.selected_file_label.config(text=f'Selected: {os.path.basename(self.filename)}')
        else:
            self.selected_file_label.config(text="No file selected")
    
    def start_sender_thread(self):
        if not self.filename:
            messagebox.showerror("Error", "Please select a file first!", parent=self)
            return
        sender_thread = threading.Thread(target=self.sender_logic)
        sender_thread.daemon = True
        sender_thread.start()
        messagebox.showinfo("Status", "Waiting for a receiver to connect...\nYour ID is "+self.host_ip, parent=self)

    def sender_logic(self):
        try:
            s = socket.socket()
            s.bind(('0.0.0.0', 8080))
            s.listen(1)
            conn, addr = s.accept()

            with open(self.filename, 'rb') as file:
                while True:
                    data = file.read(4096)
                    if not data:
                        break
                    conn.sendall(data)
            
            db_conn = connect_db()
            if db_conn:
                cursor = db_conn.cursor()
                cursor.execute("INSERT INTO transfer_history (sender_id, recipient_id, file_name, transfer_status) VALUES (%s, %s, %s, %s)",
                               (self.host_ip, addr[0], os.path.basename(self.filename), 'Sent'))
                db_conn.commit()
                cursor.close()
                db_conn.close()

            messagebox.showinfo("Success", "File sent successfully!")
            conn.close()
            self.after(100, self.destroy)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to send file: {e}")

class ReceiveWindow(Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Receive")
        self.geometry("450x560+500+200")
        self.configure(bg="#f4fdfe")
        self.resizable(False, False)
        self.setup_ui()

    def setup_ui(self):
        try:
            self.receiver_bg = PhotoImage(file="Image/receiver.png")
            Label(self, image=self.receiver_bg).place(x=0, y=0)
        except TclError as e:
            messagebox.showerror("Image Error", f"Could not load receiver.png.\nError: {e}", parent=self)
            self.destroy()
            return
            
        Label(self, text="Input sender ID", font=('arial', 10, 'bold'), bg="#f4fdfe").place(x=20, y=340)
        self.sender_id_entry = Entry(self, width=25, fg="black", border=2, bg='white', font=('arial', 15))
        self.sender_id_entry.place(x=20, y=370)
        self.sender_id_entry.focus()
        Label(self, text="File name for the incoming file:", font=('arial', 10, 'bold'), bg="#f4fdfe").place(x=20, y=420)
        self.incoming_file_entry = Entry(self, width=25, fg="black", border=2, bg='white', font=('arial', 15))
        self.incoming_file_entry.place(x=20, y=450)
        Button(self, text="Receive", width=15, height=2, font='arial 12 bold', bg="#4CAF50", fg="#fff", command=self.start_receiver_thread).place(x=150, y=500)
    
    def start_receiver_thread(self):
        sender_id = self.sender_id_entry.get()
        save_filename = self.incoming_file_entry.get()
        if not sender_id or not save_filename:
            messagebox.showerror("Input Error", "Please provide both Sender ID and a filename to save.", parent=self)
            return

        receiver_thread = threading.Thread(target=self.receiver_logic, args=(sender_id, save_filename))
        receiver_thread.daemon = True
        receiver_thread.start()

    def receiver_logic(self, sender_id, save_filename):
        try:
            s = socket.socket()
            s.connect((sender_id, 8080))
            with open(save_filename, 'wb') as file:
                while True:
                    file_data = s.recv(4096)
                    if not file_data:
                        break
                    file.write(file_data)
            
            db_conn = connect_db()
            if db_conn:
                cursor = db_conn.cursor()
                recipient_id = socket.gethostbyname(socket.gethostname())
                cursor.execute("INSERT INTO transfer_history (sender_id, recipient_id, file_name, transfer_status) VALUES (%s, %s, %s, %s)",
                               (sender_id, recipient_id, os.path.basename(save_filename), 'Received'))
                db_conn.commit()
                cursor.close()
                db_conn.close()

            messagebox.showinfo("Success", "File received successfully!", parent=self)
            s.close()
            self.after(100, self.destroy)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to receive file: {e}", parent=self)

class HistoryWindow(Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Transfer History")
        self.geometry("500x400+500+200")
        self.configure(bg="#f4fdfe")
        self.resizable(True, True)
        self.setup_ui()

    def setup_ui(self):
        tree_frame = Frame(self)
        tree_frame.pack(pady=10, padx=10, fill=BOTH, expand=True)
        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.tree = ttk.Treeview(tree_frame, columns=("ID", "Sender", "Recipient", "File", "Status"), show="headings", yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.tree.yview)
        headings = {"ID": 40, "Sender": 100, "Recipient": 100, "File": 120, "Status": 80}
        for col, width in headings.items():
            self.tree.heading(col, text=col, anchor="center")
            self.tree.column(col, width=width, anchor="center")
        self.tree.pack(fill=BOTH, expand=True)
        self.load_history()

    def load_history(self):
        db_conn = connect_db()
        if db_conn:
            try:
                cursor = db_conn.cursor()
                cursor.execute("SELECT * FROM transfer_history ORDER BY id DESC")
                for item in self.tree.get_children():
                    self.tree.delete(item)
                for transfer in cursor.fetchall():
                    self.tree.insert("", "end", values=transfer)
            finally:
                db_conn.close()

if __name__ == "__main__":
    root = Tk()
    app = MainWindow(root)
    root.mainloop()
