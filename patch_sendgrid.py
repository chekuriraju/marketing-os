from pathlib import Path
p = Path("marketing_os/tools/sendgrid_email.py")
text = p.read_text()
text = text.replace('        "Authorization": f"******",', '        "Authorization": f"Bearer {api_key}",')
p.write_text(text)
