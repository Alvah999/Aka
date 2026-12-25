"""Interactive local setup. Secrets go only to the OS keyring."""
import getpass,json,sys,subprocess
from pathlib import Path
from tkinter import Tk,filedialog
import keyring

def main():
    home=Path.home()/".aka-command"
    home.mkdir(exist_ok=True,mode=0o700)
    file=home/"personal.json"
    config=json.loads(file.read_text()) if file.exists() else {}
    while True:
        print("1 Gmail   2 YouTube   3 TikTok   4 TDB folder   5 Khan Bank folder")
        print("6 Enable connected actions   7 Disable connected actions   0 Exit")
        choice=input("Select: ").strip()
        if choice=="0":return
        if choice in ("1","2","4","5"):
            root=Tk()
            root.withdraw()
            if choice in ("1","2"):
                name="gmail" if choice=="1" else "youtube"
                path=filedialog.askopenfilename(title="Select Google Desktop OAuth client JSON",filetypes=[("JSON","*.json")])
                root.destroy()
                if path:subprocess.run([sys.executable,str(Path(__file__).with_name("connect.py")),name,path],check=True)
                continue
            path=filedialog.askdirectory(title="Choose a dedicated folder containing only this bank's statements")
            root.destroy()
            if path:config["tdb" if choice=="4" else "khan"]=path
        elif choice=="3":
            token=getpass.getpass("TikTok user access token (hidden): ").strip()
            if token:keyring.set_password("AKA-OS","tiktok",token)
        elif choice in ("6","7"):
            config["live"]=choice=="6"
        else:continue
        file.write_text(json.dumps(config))
        print("Saved. Restart local mode to apply.")

if __name__=="__main__":
    main()
