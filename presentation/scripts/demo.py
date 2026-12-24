import os,sys,uuid
from pathlib import Path
root=Path.cwd()
sys.path.insert(0,str(root))
assert os.environ["DATABASE_URL"].endswith("127.0.0.1:55439/sc_slides")
os.environ.update(JWT_SECRET_KEY=uuid.uuid4().hex*2,ATTACHMENTS_STORAGE_PATH=str(root/"presentation"/".demo"),RAG_ENABLED="false",GEMINI_API_KEY="",LLM_API_KEY="",SETTINGS_ENCRYPTION_KEY="")
from apps.backend.app.main import app
from apps.backend.app.core.security import hash_password
from database.models import *
from database.session import SessionLocal,engine
from database.base import Base
from apps.backend.app.services import ticket_service as t
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn
Base.metadata.create_all(engine)
t.ticket_reference_sequence.create(engine,checkfirst=True)
with SessionLocal() as db:
 c,b,a=[User(email=r.value+"@example.org",first_name=n,last_name=l,password_hash=hash_password(os.environ['DEMO_PASS']),role=r,is_active=True,is_verified=True) for r,n,l in [(UserRole.CLIENT,'Lina','Atlas'),(UserRole.TECHNICIAN,'Adam','Rami'),(UserRole.ADMIN,'Sara','Amal')]]
 db.add_all([c,b,a]);db.commit()
 for i,title in enumerate(['Modèle de facture incomplet','Erreur de synchronisation des stocks','Accès au journal des ventes','Écart de TVA sur un avoir','Export du grand livre en PDF','Import des écritures comptables']):
  x=t.create_ticket(db,c,dict(title=title,description=title+' dans le dossier de démonstration.',product='Sage 100',category='Assistance'))
  if i<4:
   t.take_ticket(db,x.public_id,b)
   t.change_status(db,x.public_id,b,TicketStatus.IN_PROGRESS)
   if i<2:t.change_status(db,x.public_id,b,TicketStatus.RESOLVED,'Paramétrage corrigé et vérifié.')
   if i==2:t.change_status(db,x.public_id,b,TicketStatus.WAITING_CLIENT)
dist=root/"tmp"/"ux-preview"
app.mount("/assets",StaticFiles(directory=dist/"assets"))
@app.get("/{path:path}")
def spa(path:str):return FileResponse(dist/"index.html")
uvicorn.run(app,host="127.0.0.1",port=5174,log_level="warning")


