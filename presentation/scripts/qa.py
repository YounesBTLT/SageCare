from PIL import Image
from pathlib import Path
files=[*Path('presentation/diagrams').glob('*.png'),*Path('presentation/assets').glob('*.png')]
out=Image.new('RGB',(1200,220*((len(files)+2)//3)),'#eeeedd')
for i,f in enumerate(files):
 a=Image.open(f);a.thumbnail((395,215));out.paste(a,(400*(i%3),220*(i//3)))
out.save('presentation/qa.jpg')
