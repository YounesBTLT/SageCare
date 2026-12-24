import pymupdf as p,sys
from PIL import Image
d=p.open(sys.argv[1])
out=Image.new('RGB',(1280,9*183),'gray')
for i,page in enumerate(d):
 a=page.get_pixmap(matrix=p.Matrix(318/page.rect.width,318/page.rect.width))
 out.paste(Image.frombytes('RGB',(a.width,a.height),a.samples),(320*(i%4),183*(i//4)))
out.save(sys.argv[2])
