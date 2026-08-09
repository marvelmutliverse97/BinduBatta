import pikepdf
old_pdf=pikepdf.Pdf.open("Diodes.pdf")
no_extr=pikepdf.Permissions(extract=False)
old_pdf.save("pro_new.pdf",encryption=pikepdf.Encryption(user="bbn16",owner="bindu",allow=no_extr))