import tkinter as tk


def show_popup():
	popup = tk.Tk()
	popup.title("Login/Register") # Set the title of the popup window
	popup.geometry("300x300") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

	tk.Label(popup, text="Thank you for using our application!").pack(expand=True)
	tk.Label(popup, text="Please login using your credentials.").pack(expand=False)
	tk.Label(popup, text="If you don't have an account, please register.").pack(expand=True)
	tk.Button(popup, text="Login", command=lambda: print("Login button clicked")).pack(pady=(10, 5)) # Login Button
	tk.Button(popup, text="Register", command=lambda: print("Register button clicked")).pack(pady=(5, 5))
	tk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 15)) # Button

	popup.mainloop()

if tk.Button == :
	popup = tk.Tk()
	popup.title("Login") # Set the title of the popup window
	popup.geometry("300x300") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

if __name__ == "__main__":
	show_popup()
