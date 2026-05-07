import cv2
import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox
import base64
import hashlib
import threading
from PIL import Image, ImageTk

from cryptography.fernet import Fernet

try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad, unpad
except:
    from Cryptodome.Cipher import AES
    from Cryptodome.Util.Padding import pad, unpad


# ---------------- ROOT ----------------
root = tk.Tk()
root.title("Steganography Tool")
root.geometry("1000x650")
root.configure(bg="#0f0f0f")
root.resizable(False, False)
  
selected_enc = tk.StringVar(value="Fernet")

original_img = None
encoded_img = None


# ---------------- STATUS ----------------
status = tk.Label(root, text="READY",
                  bg="#17BEBB", fg="black",
                  font=("Arial", 11, "bold"))
status.pack(side="bottom", fill="x")


# ---------------- POPUP ----------------
def show_popup(title, msg):
    messagebox.showinfo(title, msg)


# ---------------- CRYPTO ----------------
def get_key(password):
    return base64.urlsafe_b64encode(hashlib.sha256(password.encode()).digest())

def get_aes_key(password):
    return hashlib.sha256(password.encode()).digest()

def encrypt_message(msg, password):
    return Fernet(get_key(password)).encrypt(msg.encode()).decode()

def decrypt_message(msg, password):
    return Fernet(get_key(password)).decrypt(msg.encode()).decode()

def aes_encrypt(msg, password):
    key = get_aes_key(password)
    cipher = AES.new(key, AES.MODE_CBC)
    ct = cipher.encrypt(pad(msg.encode(), AES.block_size))
    return base64.b64encode(cipher.iv + ct).decode()

def aes_decrypt(msg, password):
    key = get_aes_key(password)
    data = base64.b64decode(msg)
    iv, ct = data[:16], data[16:]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return unpad(cipher.decrypt(ct), AES.block_size).decode()


# ---------------- UI TITLE ----------------
tk.Label(root, text="🔐 Steganography Tool",
         font=("Arial", 20, "bold"),
         bg="#0f0f0f", fg="#17BEBB").pack(pady=10)


# ---------------- MESSAGE INPUT ----------------
entry = tk.Entry(root,
                 font=("Arial", 12),
                 width=40,
                 bg="#1a1a1a",
                 fg="#17BEBB",
                 justify="center")
entry.pack(pady=10, ipady=8)


# ---------------- ENCRYPTION TOGGLE UI ----------------
tk.Label(root, text="Encryption Mode",
         bg="#0f0f0f", fg="#17BEBB",
         font=("Arial", 12, "bold")).pack()

toggle_frame = tk.Frame(root, bg="#0f0f0f")
toggle_frame.pack(pady=10)


def create_toggle(text, value):
    btn = tk.Button(toggle_frame,
                    text=text,
                    width=14,
                    bg="#1f1f1f",
                    fg="#17BEBB",
                    relief="flat",
                    font=("Arial", 10, "bold"))
    btn.pack(side="left", padx=15)

    def select():
        selected_enc.set(value)
        update_ui()

    def on_enter(e):
        if selected_enc.get() != value:
            btn.config(bg="#17BEBB", fg="black")

    def on_leave(e):
        if selected_enc.get() != value:
            btn.config(bg="#1f1f1f", fg="#17BEBB")

    def update_ui():
        for b in toggle_frame.winfo_children():
            b.config(bg="#1f1f1f", fg="#17BEBB")
        btn.config(bg="#17BEBB", fg="black")
        status.config(text=f"Encryption: {selected_enc.get()}")

    btn.config(command=select)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)

    return btn


create_toggle("Fernet", "Fernet")
create_toggle("AES", "AES")


# ---------------- IMAGE DISPLAY ----------------
def show_images():
    global original_img, encoded_img

    if original_img is None or encoded_img is None:
        return

    o = cv2.cvtColor(original_img, cv2.COLOR_BGR2RGB)
    e = cv2.cvtColor(encoded_img, cv2.COLOR_BGR2RGB)

    o = cv2.resize(o, (350, 250))
    e = cv2.resize(e, (350, 250))

    o_img = ImageTk.PhotoImage(Image.fromarray(o))
    e_img = ImageTk.PhotoImage(Image.fromarray(e))

    original_label.config(image=o_img)
    original_label.image = o_img

    encoded_label.config(image=e_img)
    encoded_label.image = e_img


# ---------------- ENCODE ----------------
def encode_image():
    path = filedialog.askopenfilename()
    if not path:
        return

    msg = entry.get()
    password = simpledialog.askstring("Password", "Enter Password:", show="*")
    if not password:
        return

    threading.Thread(target=encode_task, args=(path, msg, password), daemon=True).start()


def encode_task(path, msg, password):
    global original_img, encoded_img

    img = cv2.imread(path)
    original_img = img.copy()

    if selected_enc.get() == "Fernet":
        msg = encrypt_message(msg, password)
    else:
        msg = aes_encrypt(msg, password)

    data = msg.encode("utf-8")
    header = len(data).to_bytes(4, "big")
    full_data = header + data

    flat = img.reshape(-1, 3)

    idx = 0
    for byte in full_data:
        for i in range(8):
            bit = (byte >> (7 - i)) & 1
            flat[idx][0] = (flat[idx][0] & 254) | bit
            idx += 1

    encoded_img = img.copy()

    save = filedialog.asksaveasfilename(defaultextension=".png")
    if save:
        cv2.imwrite(save, img)

    root.after(0, show_images)
    root.after(0, lambda: status.config(text="Encrypted Successfully 🔐"))
    root.after(0, lambda: show_popup("Success", "Message Encrypted Successfully 🔐"))


# ---------------- DECODE ----------------
def decode_image():
    path = filedialog.askopenfilename()
    if not path:
        return

    password = simpledialog.askstring("Password", "Enter Password:", show="*")
    if not password:
        return

    threading.Thread(target=decode_task, args=(path, password), daemon=True).start()


def decode_task(path, password):
    img = cv2.imread(path)
    flat = img.reshape(-1, 3)

    bits = []

    try:
        for i in range(len(flat)):
            bits.append(flat[i][0] & 1)

        byte_array = bytearray()

        for i in range(0, len(bits), 8):
            chunk = bits[i:i+8]
            if len(chunk) < 8:
                break

            val = 0
            for b in chunk:
                val = (val << 1) | b

            byte_array.append(val)

        msg_len = int.from_bytes(byte_array[:4], "big")
        enc_msg = byte_array[4:4+msg_len].decode("utf-8")

        if selected_enc.get() == "Fernet":
            msg = decrypt_message(enc_msg, password)
        else:
            msg = aes_decrypt(enc_msg, password)

        root.after(0, lambda: show_popup("Decrypted Message", msg))
        root.after(0, lambda: status.config(text="Decrypted Successfully 🔓"))

    except:
        root.after(0, lambda: status.config(text="Wrong Password / Corrupt Image ❌"))
        root.after(0, lambda: messagebox.showerror("Error", "Decryption Failed"))


# ---------------- BUTTONS ----------------
tk.Button(root, text="🔐 HIDE MESSAGE",
          bg="#17BEBB", fg="black",
          width=25, height=2,
          command=encode_image).pack(pady=10)

tk.Button(root, text="🔓 REVEAL MESSAGE",
          bg="#17BEBB", fg="black",
          width=25, height=2,
          command=decode_image).pack(pady=5)


# ---------------- IMAGE AREA ----------------
img_frame = tk.Frame(root, bg="#0f0f0f")
img_frame.pack(pady=15)

original_label = tk.Label(img_frame, bg="#1a1a1a")
original_label.grid(row=0, column=0, padx=20)

encoded_label = tk.Label(img_frame, bg="#1a1a1a")
encoded_label.grid(row=0, column=1, padx=20)


root.mainloop()