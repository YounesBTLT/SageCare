from PIL import Image
from pathlib import Path
import pymupdf as p
a=Path('presentation/assets')
Image.open(a/'login.png').crop((88,68,340,147)).save(a/'sagecare.png')
d=p.open('rapport_latex/figures/screenshots/assistant-technicien-anonymise.pdf')
d[0].get_pixmap(matrix=p.Matrix(2150/d[0].rect.width,2150/d[0].rect.width)).save(a/'assistant.png')
im=Image.open(a/'assistant.png');im.thumbnail((750,420));im.save('presentation/ai.png')
for n in ['python','vitejs','typescript','react','vitest']:
 print(n,Image.open(a/(n+'.png')).getbbox())
