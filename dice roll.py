import tkinter as tk
from PIL import Image, ImageTk
import random
root = tk.Tk()
root.geometry("400x400")
root.title("Roll the Dice")
dice = [r"C:\Users\Bindu Narayani\OneDrive\Desktop\rolldice\dice1.webp",r"C:\Users\Bindu Narayani\OneDrive\Desktop\rolldice\dice2.webp",r"C:\Users\Bindu Narayani\OneDrive\Desktop\rolldice\dice2.webp",r"C:\Users\Bindu Narayani\OneDrive\Desktop\rolldice\dice4.webp",r"C:\Users\Bindu Narayani\OneDrive\Desktop\rolldice\dice5.webp",r"C:\Users\Bindu Narayani\OneDrive\Desktop\rolldice\dice6.webp"]
image1 = ImageTk.PhotoImage(Image.open(random.choice(dice)))
label1 = tk.Label(root, image=image1)
label1.image = image1
label1.pack(expand=True)
def rolling_dice():
    new_image = ImageTk.PhotoImage(Image.open(random.choice(dice)))
    label1.configure(image=new_image)
    label1.image = new_image  # update reference
button = tk.Button(root, text="Roll the dice", fg="green", command=rolling_dice)
button.pack(expand=True)
root.mainloop()
