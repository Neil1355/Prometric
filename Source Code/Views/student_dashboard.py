import os
import sys
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Model')))
import models as ml

def launch_student_dashboard(student_id):
    data = ml.get_student_dashboard_data(student_id)
    if not data:
        messagebox.showerror(
            "Dashboard Error",
            "Student dashboard could not be loaded. Please verify database tables and try again."
        )
        print("Student not found or dashboard data incomplete.")
        return

    student_name = data["name"]
    course = data["course"]
    pending_count = data["pending_count"]
    completed_count = data["completed_count"]
    tutors = data["tutors"]

    root = tk.Tk()
    root.title("Student Dashboard - ProMetric")
    root.geometry("850x550")
    root.config(bg="black")

    base_dir = os.path.dirname(__file__)
    image_path = os.path.join(base_dir, "Dashboard_bg.jpeg")
    try:
        bg_img = Image.open(image_path)
        bg_img = bg_img.resize((850, 550), Image.Resampling.LANCZOS)
        bg_photo = ImageTk.PhotoImage(bg_img)
        bg_label = tk.Label(root, image=bg_photo)
        bg_label.image = bg_photo
        bg_label.place(x=0, y=0, relwidth=1, relheight=1)
    except Exception as e:
        print("Background image load error:", e)

    frame = tk.Frame(root, bg="white", padx=20, pady=20, width=740, height=440, bd=1, relief="solid")
    frame.place(relx=0.5, rely=0.5, anchor="center")
    frame.pack_propagate(False)

    # back button to host
    try:
        ml.make_back_button(root, ml.launch_host, text='\u2190 Back')
    except Exception:
        pass

    tk.Label(frame, text="Student Dashboard", font=("Arial", 16, "bold"), bg="white").grid(row=0, column=0, columnspan=4, pady=10)
    tk.Label(frame, text=f"Hey, {student_name}", font=("Arial", 12, "bold"), bg="white").grid(row=1, column=0, sticky="w", pady=5)
    tk.Label(frame, text=f"Student ID: {student_id}", bg="white").grid(row=2, column=0, sticky="w")
    tk.Label(frame, text=f"Course Program: {course}", bg="white").grid(row=3, column=0, sticky="w")
    tk.Label(frame, text="Academic Standing: Good", bg="white").grid(row=5, column=0, sticky="w")

    tk.Label(frame, text=f"Pending Ratings: {pending_count}", bg="white", font=("Arial", 11)).grid(row=2, column=2, sticky="w")
    tk.Label(frame, text=f"Completed Ratings: {completed_count}", bg="white", font=("Arial", 11)).grid(row=3, column=2, sticky="w")

    tk.Label(frame, text="Tutors Awaiting Feedback", font=("Arial", 11, "bold"), bg="white").grid(row=5, column=0, columnspan=4, pady=(20, 5), sticky="w")

    selected_tutor = tk.StringVar(value="")

    if tutors:
        for i, tutor in enumerate(tutors):
            rb = tk.Radiobutton(
                frame,
                text=tutor,
                variable=selected_tutor,
                value=tutor,
                bg="white"
            )
            rb.grid(row=6 + i, column=0, columnspan=3, sticky="w")

        # Preselect first tutor to avoid empty-selection friction.
        if tutors:
            selected_tutor.set(tutors[0])

        def open_feedback_window():
            tutor_label = selected_tutor.get().strip()
            if not tutor_label and tutors:
                tutor_label = tutors[0]
            if not tutor_label:
                messagebox.showwarning("No Selection", "Please select a tutor to rate.")
                return

            # Display format is "Name (Subject)"; feedback lookup expects name.
            tutor_name = tutor_label.rsplit(" (", 1)[0].strip()
            ml.launch_script('feedback.py', args=[tutor_name, student_id], root=root)

        tk.Button(
            frame,
            text="Rate Selected Tutor",
            bg="#0b5394",
            fg="white",
            font=("Arial", 11, "bold"),
            padx=10,
            pady=5,
            command=open_feedback_window
        ).grid(row=6 + len(tutors) + 1, column=0, columnspan=4, pady=20)
    else:
        tk.Label(
            frame,
            text="\U0001F389 You've rated all your tutors for this month! Check back later.",
            font=("Arial", 11, "italic"),
            fg="#2e8b57",
            bg="white"
        ).grid(row=6, column=0, columnspan=4, pady=15)

    tk.Button(
        frame,
        text="Exit",
        command=root.destroy,
        bg="#c0392b",
        fg="white",
        width=15,
    ).grid(row=7 + len(tutors) + 1, column=0, columnspan=4, pady=10)

    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        try:
            launch_student_dashboard(int(sys.argv[1]))
        except Exception as e:
            messagebox.showerror("Dashboard Error", f"Failed to open student dashboard.\n{e}")
