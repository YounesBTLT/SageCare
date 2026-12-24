from pathlib import Path
import pymupdf as p,shutil
r=Path('rapport_latex')
d=Path('presentation/diagrams/imrasoft.svg')
svg='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="344"><path d="M600 99V181M200 181V133H1000V181" stroke="#a47d27" stroke-width="4" fill="none"/>'
def block(x,y,w,h,lines,top=False):
 global svg
 svg+=f'<rect x="{x-w/2}" y="{y}" width="{w}" height="{h}" fill="{"#96711E" if top else "#FFF4E9"}"/>'
 for j,line in enumerate(lines):
  svg+=f'<text x="{x}" y="{y+37+34*j}" font-family="Arial" font-size="{26 if not j else 23}" font-weight="{"bold" if not j else "normal"}" fill="{"white" if top else "#302A23"}" text-anchor="middle">{line}</text>'
block(600,2,564,96,['Direction générale','Hicham MAKHELLA, fondateur et gérant'],True)
for i,v in enumerate([['Conseil','Intégration Sage et','accompagnement client'],['Maintenance et support','Assistance technique et','fonctionnelle, télémaintenance','et mises à jour'],['Développement','Solutions spécifiques,','interopérabilité, bases de','données et suivi de projets']]):block(200+400*i,180,384,160,v)
d.write_text(svg+'</svg>',encoding='utf8')
shutil.copy(d,r/'figures/diagrams')
(r/'figures/diagrams/imrasoft.pdf').write_bytes(p.open(d).convert_to_pdf())
f=r/'chapitre1.tex'
s=f.read_text(encoding='utf8')
s=s[:s.index('IMRASOFT est une société') if 'IMRASOFT est une société' in s else s.index('Fondée en 2011')]+r"""IMRASOFT est une société à responsabilité limitée (SARL) fondée en 2011 à Agadir par M. Hicham MAKHELLA, qui en assure la gérance~\cite{imrasoft-presentation,imrasoft-kerix,imrasoft-linkedin}. L’entreprise accompagne les PME et les PMI dans le déploiement de solutions Sage pour la comptabilité, la gestion commerciale, la paie et les ressources humaines.

\subsection{Organisation fonctionnelle}

IMRASOFT présente trois domaines de compétences~\cite{imrasoft-competences}. Le conseil couvre l’intégration de Sage et l’accompagnement des clients. La maintenance comprend l’assistance technique et fonctionnelle, la télémaintenance, le suivi des clients et les mises à jour logicielles. Le développement répond aux besoins spécifiques des clients, notamment en matière d’interopérabilité, de conception de bases de données et d’accompagnement de projets.

\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{imrasoft.pdf}
\caption{Structure fonctionnelle reconstituée à partir des informations publiques d'IMRASOFT}
\end{figure}

SageCare répond aux besoins du support technique en centralisant le suivi des demandes et en facilitant la consultation des articles Sage. Sa réalisation mobilise des compétences en développement logiciel, de la modélisation des données à la conception des interfaces.

"""+s[s.index(r'\subsection{Positionnement du stage}'):]
f.write_text(s,encoding='utf8')
b=r/'bibliography/references.bib'
if 'imrasoft-kerix' not in b.read_text(encoding='utf8'):
 with b.open('a',encoding='utf8') as out:out.write("""
@online{imrasoft-kerix,author={{Kerix}},title={IMRASOFT, fiche entreprise et dirigeant},url={https://www.kerix.net/fr/annuaire-entreprise/imrasoft}}
@online{imrasoft-linkedin,author={{IMRASOFT}},title={Présentation de l’entreprise sur LinkedIn},url={https://www.linkedin.com/company/imrasoft/}}
""")
