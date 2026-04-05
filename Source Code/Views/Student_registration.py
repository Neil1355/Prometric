import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
import sys
import os

# Add model path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Model')))
import models as ml

# Predefined course and center options
COURSES = ["Math", "Science", "English", "History", "Programming", "Physics", "Chemistry", "Biology", "Other"]
CENTERS = ["Downtown", "North Branch", "South Branch", "East Campus", "West Campus", "Online", "Other"]


def on_course_change(event=None):
    """Handle course dropdown selection - append to course field with comma"""
    selected = course_dropdown.get()
    if selected and selected != "Select a course":
        current = course_var.get().strip()
        if selected == "Other":
            # Show custom course textbox
            course_custom_entry.grid(row=course_custom_row, column=1, pady=5)
            course_custom_label.grid(row=course_custom_row - 1, column=0, sticky='w', pady=(5, 0))
            course_dropdown.set("Select a course")
        else:
            # Hide custom course textbox
            course_custom_entry.grid_remove()
            course_custom_label.grid_remove()
            # Append to course field with comma
            if current:
                course_var.set(current + ", " + selected)
            else:
                course_var.set(selected)
            course_dropdown.set("Select a course")


def on_center_change(event=None):
    """Handle center dropdown selection"""
    selected = center_dropdown.get()
    if selected and selected != "Select a center":
        if selected == "Other":
            # Show custom center textbox
            center_custom_entry.grid(row=center_custom_row, column=1, pady=5)
            center_custom_label.grid(row=center_custom_row - 1, column=0, sticky='w', pady=(5, 0))
            center_dropdown.set("Select a center")
        else:
            # Hide custom center textbox
            center_custom_entry.grid_remove()
            center_custom_label.grid_remove()
            center_var.set(selected)
            center_dropdown.set("Select a center")


def register():
    full_name = full_name_var.get()
    email = email_var.get()
    phone = phone_var.get()
    course = course_var.get().strip()
    center = center_var.get().strip()
    
    # Include custom entries if "Other" was used
    if not center:
        center_custom = center_custom_var.get().strip()
        if center_custom:
            center = center_custom
    
    # For course, custom entry should be appended with comma if "Other" was selected
    course_custom = course_custom_var.get().strip()
    if course_custom:
        course = (course + ", " + course_custom).strip(", ")
    
    password = pass_var.get()
    confirm_password = conf_pass_var.get()

    if not all([full_name, email, phone, course, center, password, confirm_password]):
        messagebox.showwarning("Missing Fields", "Please fill all required fields.")
    elif password != confirm_password:
        messagebox.showerror("Password Mismatch", "Passwords do not match.")
    else:
        data = {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "course": course,
            "center": center,
            "password": password,
            "security_question": sec_question_var.get() or None,
            "security_answer": sec_answer_var.get() or None
        }
        if ml.register_student(data):
            messagebox.showinfo("Success", "Student Registered Successfully!")
            clear_fields()
            ml.launch_student_login(root)
        else:
            messagebox.showerror("Error", "Registration Failed!")


def clear_fields():
    full_name_var.set("")
    email_var.set("")
    phone_var.set("")
    course_var.set("")
    center_var.set("")
    pass_var.set("")
    conf_pass_var.set("")
    sec_question_var.set("Select one")
    sec_answer_var.set("")
    course_custom_var.set("")
    center_custom_var.set("")
    course_dropdown.set("Select a course")
    center_dropdown.set("Select a center")
    course_custom_entry.grid_remove()
    course_custom_label.grid_remove()
    center_custom_entry.grid_remove()
    center_custom_label.grid_remove()



root = tk.Tk()
root.title("Student Registration - ProMetric")
root.geometry("620x900")
root.config(bg="black")

base_dir = os.path.dirname(__file__)
image_path = os.path.join(base_dir, "login_bg.jpg")
bg_img = Image.open(image_path)
bg_img = bg_img.resize((620, 900), Image.Resampling.LANCZOS)
bg_photo = ImageTk.PhotoImage(bg_img)

bg_label = tk.Label(root, image=bg_photo)
bg_label.place(x=0, y=0, relwidth=1, relheight=1)

full_name_var = tk.StringVar()
email_var = tk.StringVar()
phone_var = tk.StringVar()
course_var = tk.StringVar()
center_var = tk.StringVar()
pass_var = tk.StringVar()
conf_pass_var = tk.StringVar()
sec_question_var = tk.StringVar()
sec_answer_var = tk.StringVar()
course_custom_var = tk.StringVar()
center_custom_var = tk.StringVar()

frame = tk.Frame(root, bg="white", padx=20, pady=20, width=540, height=800)
frame.place(relx=0.5, rely=0.5, anchor='center')
frame.pack_propagate(False)

try:
    ml.make_back_button(root, ml.launch_host, text='\u2190 Back')
except Exception:
    pass

tk.Label(frame, text="Student Registration", font=("Arial", 16, "bold"), bg="white").grid(row=0, column=0, columnspan=2, pady=10)

# Row 1: Full Name
tk.Label(frame, text="Full Name:", anchor='w', bg="white").grid(row=1, column=0, sticky='w', pady=5)
tk.Entry(frame, textvariable=full_name_var, width=40).grid(row=1, column=1, pady=5)

# Row 2: Email
tk.Label(frame, text="Email Address:", anchor='w', bg="white").grid(row=2, column=0, sticky='w', pady=5)
tk.Entry(frame, textvariable=email_var, width=40).grid(row=2, column=1, pady=5)

# Row 3: Phone
tk.Label(frame, text="Phone Number:", anchor='w', bg="white").grid(row=3, column=0, sticky='w', pady=5)
tk.Entry(frame, textvariable=phone_var, width=40).grid(row=3, column=1, pady=5)

# Row 4-5: Course (Dropdown + Custom)
tk.Label(frame, text="Course:", anchor='w', bg="white").grid(row=4, column=0, sticky='w', pady=5)
course_dropdown = ttk.Combobox(frame, values=["Select a course"] + COURSES, state='readonly', width=36)
course_dropdown.set("Select a course")
course_dropdown.grid(row=4, column=1, pady=5)
course_dropdown.bind("<<ComboboxSelected>>", on_course_change)

course_custom_row = 5
course_custom_label = tk.Label(frame, text="If Other, please specify:", anchor='w', bg="white", font=("Arial", 9, "italic"))
course_custom_entry = tk.Entry(frame, textvariable=course_custom_var, width=40)

# Row 6: Course (as selected)
tk.Label(frame, text="Selected Course(s):", anchor='w', bg="white").grid(row=6, column=0, sticky='w', pady=5)
course_display = tk.Entry(frame, textvariable=course_var, width=40, bg="#f0f0f0")
course_display.grid(row=6, column=1, pady=5)

# Row 7-8: Center (Dropdown + Custom)
tk.Label(frame, text="Center:", anchor='w', bg="white").grid(row=7, column=0, sticky='w', pady=5)
center_dropdown = ttk.Combobox(frame, values=["Select a center"] + CENTERS, state='readonly', width=36)
center_dropdown.set("Select a center")
center_dropdown.grid(row=7, column=1, pady=5)
center_dropdown.bind("<<ComboboxSelected>>", on_center_change)

center_custom_row = 8
center_custom_label = tk.Label(frame, text="If Other, please specify:", anchor='w', bg="white", font=("Arial", 9, "italic"))
center_custom_entry = tk.Entry(frame, textvariable=center_custom_var, width=40)

# Row 9: Password
tk.Label(frame, text="Password:", anchor='w', bg="white").grid(row=9, column=0, sticky='w', pady=5)
tk.Entry(frame, textvariable=pass_var, width=40, show="*").grid(row=9, column=1, pady=5)

# Row 10: Confirm Password
tk.Label(frame, text="Confirm Password:", anchor='w', bg="white").grid(row=10, column=0, sticky='w', pady=5)
tk.Entry(frame, textvariable=conf_pass_var, width=40, show="*").grid(row=10, column=1, pady=5)

# Row 11: Security Question
tk.Label(frame, text="Security Question:", anchor='w', bg="white").grid(row=11, column=0, sticky='w', pady=5)
security_cb = ttk.Combobox(
    frame,
    textvariable=sec_question_var,
    values=[
        "Select one",
        "What's your Mother's maiden name?",
        "What's your Best friend's name?",
        "What's your Place of birth?",
    ],
    state='readonly',
    width=36
)
security_cb.current(0)
security_cb.grid(row=11, column=1, pady=5)

# Row 12: Security Answer
tk.Label(frame, text="Security Answer:", anchor='w', bg="white").grid(row=12, column=0, sticky='w', pady=5)
tk.Entry(frame, textvariable=sec_answer_var, width=40).grid(row=12, column=1, pady=5)

# Row 13: Buttons
next_row = 13
tk.Button(frame, text="Register", command=register, bg="#0b5394", fg="white", width=12).grid(row=next_row, column=0, pady=18)
tk.Button(frame, text="Clear", command=clear_fields, width=12).grid(row=next_row, column=1, pady=18)

# Row 14: Login Link
login_label = tk.Label(frame, text="Already Registered? Login", fg="blue", bg="white", cursor="hand2")
login_label.grid(row=next_row + 1, column=0, columnspan=2, pady=(5, 0))
login_label.bind("<Button-1>", lambda e: ml.launch_student_login(root))

root.mainloop()
