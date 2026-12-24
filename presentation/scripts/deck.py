from pathlib import Path
import os
from pptx import Presentation
from pptx.util import Pt
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR,MSO_AUTO_SIZE
from pptx.dml.color import RGBColor
from PIL import Image
os.chdir(Path(__file__).resolve().parents[1])
P=Presentation();P.slide_width=Pt(960);P.slide_height=Pt(540)
K='212023';G='937019';W='FFFFFF';M='554E48';L='FDF3F0';gold='BFA22E';B='B58E4B'
sections=['General introduction','Project context','System design','Implementation and results','Conclusion and outlook']
nav=['General\nintroduction','Project\ncontext','System\ndesign','Implementation\nand results','Conclusion\nand outlook']
C=RGBColor.from_string
def txt(t,x,y,w,h,z=19,b=False,c=K,a='left',font='Calibri',it=False):
 sh=s.shapes.add_textbox(*map(Pt,(x,y,w,h)));f=sh.text_frame;f.clear();f.word_wrap=True;f.auto_size=MSO_AUTO_SIZE.NONE
 f.margin_top=f.margin_bottom=f.margin_left=f.margin_right=0;f.vertical_anchor=MSO_ANCHOR.MIDDLE
 for i,l in enumerate(t.split('\n')):
  p=f.add_paragraph() if i else f.paragraphs[0];p.alignment=getattr(PP_ALIGN,a.upper());p.space_after=Pt(0);p.space_before=Pt(0);p.line_spacing=1.0
  r=p.add_run();r.text=l;r.font.name=font;r.font.size=Pt(z);r.font.bold=b;r.font.color.rgb=C(c);r.font.italic=it
 return sh
def mid(t,x,y,w,h,z=19,b=False,c=K):return txt(t,x,y,w,h,z,b,c,'center')
def rect(x,y,w,h,c=L,oval=False):
 sh=s.shapes.add_shape(MSO_SHAPE.OVAL if oval else MSO_SHAPE.RECTANGLE,*map(Pt,(x,y,w,h)));sh.fill.solid();sh.fill.fore_color.rgb=C(c);sh.line.fill.background();sh.shadow.inherit=False
def line(x,y,X,Y,c=gold,w=1.6):
 sh=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,*map(Pt,(x,y,X,Y)));sh.line.color.rgb=C(c);sh.line.width=Pt(w)
def pic(n,x,y,w,h):
 f=Path(('diagrams/' if n in ['roles','classes','creation','resolution'] else 'assets/')+n+'.png')
 iw,ih=Image.open(f).size;k=min(w/iw,h/ih)
 s.shapes.add_picture(str(f),*map(Pt,(x+(w-iw*k)/2,y+(h-ih*k)/2,iw*k,ih*k)))
def new(note,src='',bg=W):
 global s,n
 s=P.slides.add_slide(P.slide_layouts[6]);n=len(P.slides)
 fill=s.background.fill;fill.solid();fill.fore_color.rgb=C(bg)
 s.notes_slide.notes_text_frame.text=note+('\n\nSources\n'+src if src else '')
 if n>1:txt(str(n),910,503,28,24,12,True,K if bg==W else W,'right','Georgia')
def slide(title,note,src='',soft=False):
 new(note,src)
 if soft:rect(574,151,386,349,'FFF6F3',True)
 for i,t in enumerate(nav):mid(t,i*192,3,192,44,15,True,G if sec==i else M)
 line(0,53,960,53,'F5E8DA',3);end=96+192*sec;line(0,53,end,53,accent,3);rect(end-6,47,12,12,accent,True)
 txt(title,32,64,906,41,26,True,K,'left','Calibri')
 line(0,111,267,111,accent,1.5);rect(264,108,6,6,accent,True)
def sep(i,note):
 global sec,accent
 sec=i;accent=[gold,gold,B,'C28232',gold][i]
 new(note,bg=[gold,gold,B,'D0A866',gold][i])
 txt(sections[i].replace(' and ','\nand '),68,109,797,164,54,True,W,'left','Calibri')
 txt('0'+str(i+1),443,245,473,276,196,True,['CCB355','CCB355','C5A56D','DDBD87','CCB355'][i],'right','Arial Black')
def textpair(label,body,x,y,w,z=18):
 txt(label,x,y,w,36,22,True,G);txt(body,x,y+39,w,69,z,False,K)
def flow(labels,sub,top=255):
 m=len(labels);dx=862/m
 line(49+dx/2,top,911-dx/2,top,B,2.5)
 for i,label in enumerate(labels):
  x=49+dx*(i+.5);rect(x-19,top-19,38,38,G,True);mid(str(i+1),x-19,top-19,38,38,18,True,W)
  mid(label,x-dx/2,top-84,dx,55,20,True);mid(sub[i],x-dx/2+5,top+30,dx-10,85,17,False,M)
def matrix(items):
 line(480,148,480,475,'E9D9BB');line(55,308,905,308,'E9D9BB')
 for i,(h,t) in enumerate(items):textpair(h,t,75+i%2*443,164+i//2*166,365,18)
report='rapport_latex/chapitre1.tex'
org='https://imrasoft.ma/qui-sommes-nous/\nhttps://imrasoft.ma/nos-competences/\nhttps://www.kerix.net/fr/annuaire-entreprise/imrasoft\nhttps://www.linkedin.com/company/imrasoft/'
ticket='apps/backend/app/services/ticket_service.py\napps/backend/app/api/v1/endpoints/tickets.py'
audit='output/rapport_audit_2026-10-08/FINAL_TEST_RESULTS.md\ndocumentation/audits/AUDIT_RAPPORT_SAGECARE_2026-10-15.md'
new('Good morning. I am Younes Boutalloult. During my summer internship at IMRASOFT, I built SageCare to help clients and technicians work through Sage ERP issues. This is an independent academic project.',report+'\nrapport_latex/config/metadata.tex')
campus=s.shapes.add_picture('assets/background.png',0,0,Pt(960),Pt(540))
campus.crop_top=.13
campus.crop_bottom=1-.13-1414*9/16/2000
pic('ensias',39,17,104,80);pic('imrasoft',367,2,226,112);pic('um5logo',799,12,125,92)
mid('Summer internship project',50,117,860,32,21,True)
mid('Data & Software Science (DSS)     /     ENSIAS     /     2025–2026',20,150,920,27,16,False,M)
line(76,195,884,195,K);line(76,337,884,337,K)
txt('SageCare',65,200,830,66,47,True,G,'center','Arial Black',True)
mid('Design and development of a technical support platform\nfor Sage ERP users',42,262,876,66,24,True)
for x,label,val in [(89,'Presented by','Younes BOUTALLOULT'),(510,'Academic supervisor','Taoufik RACHAD'),(510,'Industry supervisor','Hassan BEN HAJ BOUIH')]:
 y=361 if label!='Industry supervisor' else 427
 txt(label,x,y,397,25,16,True,'A84C37');txt(val,x,y+25,405,30,19,True)
txt('24 June – 24 August 2026',89,433,400,30,17,False,M)
new('I will begin with a support request, explain the design choices behind it, then demonstrate the three workspaces. I will finish with the test results and the remaining validation work.')
rect(467,70,487,456,'FFF4F1',True);line(78,55,883,55,gold,3)
txt('Outline',77,74,790,87,52,True,G,'left','Arial Black',True)
for i,h in enumerate(sections):
 mid('✦',83,178+i*55,45,42,28,True,gold);txt(h,141,178+i*55,744,42,24,False,K,'left','Consolas')
sep(0,'Consider a user who cannot export a ledger before a reporting deadline. What information would a technician need to help?')
slide('From an ERP issue to a support ticket','An ERP system connects activities such as accounting and sales. A blocked export can interrupt the work of an entire team. A ticket gives both parties a common reference for the problem and its resolution.',report)
mid('A client cannot export the general ledger as a PDF.',38,141,884,58,26,True)
flow(['Client report','Technical diagnosis','Resolution record'],['The client identifies the Sage product and describes the error.','The technician checks the symptoms and requests any missing details.','The ticket preserves the fix and the client’s response.'],300)
sep(1,'I will explain how the work of an ERP integrator shaped the project requirements.')
slide('IMRASOFT, the host company','Hicham Makhella founded IMRASOFT in 2011 and manages the company. Its work continues after deployment, when users need help applying procedures in their own business context.',org+'\n'+report)
pic('imrasoft',603,167,310,223)
textpair('Company profile','IMRASOFT is a limited liability company (SARL) based in Agadir, Morocco. It began operations in 2011.',60,148,513)
textpair('Sage integration','The company helps small and medium-sized businesses deploy Sage management software.',60,266,513)
textpair('Business applications','Its work covers accounting, sales management, payroll and human resources.',60,380,513)
slide('IMRASOFT’s areas of expertise','This is a functional reconstruction. The branches show areas of expertise. They do not establish reporting lines or identify a host department. SageCare addresses a support need through software development.',org+'\nFounder information supplied by the presenter.')
line(480,210,480,260);line(174,238,786,238)
for x in [174,786]:line(x,238,x,260)
rect(259,132,442,80,G);mid('General management',260,139,440,31,21,True,W);mid('Hicham MAKHELLA, founder and manager',260,171,440,29,17,False,W)
for i,(h,t) in enumerate([('Consulting','Sage integration and\nclient guidance'),('Maintenance and support','Technical and functional support,\nremote assistance, client follow-up\nand software updates'),('Software development','Custom applications, interoperability,\ndatabase design and\nproject support')]):
 x=34+i*306;rect(x,260,280,136);mid(h,x,266,280,34,18,True,G);mid(t,x+4,300,272,88,15.5)
mid('SageCare applies software development to technical support needs.',22,411,916,44,19,True)
mid("Structure fonctionnelle reconstituée à partir des informations publiques d'IMRASOFT",28,463,904,27,13,False,M)
slide('Two obstacles to effective support','These are the problems that motivated the project. The internship did not establish a baseline for response time, so I make no claim about time saved.',report,True)
for i,(h,t,r) in enumerate([('Scattered exchanges','Who is handling the issue, and what has already been tried?','A shared ticket records the assignee, messages and status changes.'),('Hard-to-find guidance','Which article addresses the error in this version of Sage?','The assistant links its answer to source articles that users can check.')]):
 y=156+170*i;textpair(h,t,63,y,345);line(418,y+59,504,y+59,G,2);rect(499,y+54,10,10,G,True);txt(r,535,y+6,367,107,20,True)
slide('How SageCare connects clients and technicians','A client can look up an article before opening a ticket. The assistant does not automatically convert a question into a request. Once a ticket exists, an administrator can assign it or a technician can take it.',ticket+'\nREADME.md')
pic('sagecare',356,137,248,73)
flow(['Client','Administrator','Technician','Client'],['Searches the documentation or opens a ticket.','Can assign the ticket to a technician.','Investigates the issue and records the fix.','Reviews the outcome and closes or reopens the ticket.'],311)
slide('Functional objectives','The application combines ticket management and document search. Each role has a distinct task, while the ticket provides a shared history.',ticket+'\nREADME.md')
for x in [320,640]:
 for y in [207,410]:line(480,305,x,y,'B28D37',2.5);rect(x-6,y-6,12,12,G,True)
rect(367,192,226,226,'FBEEE7',True);mid('SageCare',368,274,224,64,29,True,G)
for i,(h,t) in enumerate([('Report an issue','Describe symptoms and attach files.'),('Assign work','Give each ticket a clear owner.'),('Track progress','Review messages and status changes.'),('Find guidance','Check answers against Sage articles.')]):
 x=22+616*(i%2);y=147+193*(i//2);rect(x,y,300,118,W);mid(h,x,y,300,48,21,True,G);mid(t,x+5,y+43,290,62,18)
slide('Quality requirements','These are design requirements. The audit provides evidence for some controls, while performance under load and answer quality still require evaluation.',ticket+'\n'+audit)
matrix([('Access control','Restrict each role to the records and actions it needs.'),('Traceability','Keep a history of ticket changes and log sensitive administrative actions.'),('Data integrity','Prevent two technicians from claiming the same ticket at the same time.'),('Verifiable answers','Show the source articles so users can check the assistant’s advice.')])
slide('Development timeline','I reviewed progress and technical questions with Hassan Ben Haj Bouih. These workstreams overlapped. The dates mark the internship boundaries, since the report does not establish exact dates for each phase.',report)
mid('24 June – 24 August 2026',20,141,920,53,27,True,G)
flow(['Analysis','Development','Knowledge base','Validation'],['Define roles, ticket states and the data model.','Build the API and React workspaces.','Prepare articles, integrate search and orchestrate the pipeline.','Test the workflows and correct defects.'],295)
mid('Supervisor reviews and report writing continued throughout the internship.',28,447,904,37,17,False,M)
sep(2,'I will follow the same ticket through four views of the system, starting with permissions and ending with the resolution transaction.')
slide('Use cases by role','Clients and technicians can both consult the assistant. Only clients can create support tickets. A technician can take a ticket from the unassigned queue, while an administrator can assign it explicitly.',ticket+'\napps/frontend/src/app/router.tsx')
pic('roles',42,121,427,397)
textpair('Client','Opens a ticket and checks the outcome of the proposed fix.',503,144,391)
textpair('Technician','Takes responsibility for an issue before changing its status.',503,260,391)
textpair('Administrator','Coordinates assignments and controls access to the platform.',503,375,391)
slide('Core classes in the ticket model','The User class serves two roles on Ticket. Every ticket has one client and at most one assigned technician. Messages record what people write. History entries record events and carry a visibility flag. The diagram shows a subset of the SQLAlchemy model.','database/models/user.py\ndatabase/models/ticket.py\ndatabase/models/ticket_message.py\ndatabase/models/ticket_history.py')
pic('classes',27,130,890,378)
slide('Ticket creation','The API checks the authenticated role and ignores any client-supplied priority. The service uses a database sequence for the reference. It records the creation event and notifications before committing the transaction and returning HTTP 201.',ticket+'\napps/frontend/src/pages/client/ClientNewTicketPage.tsx')
pic('creation',24,121,904,397)
slide('Ticket assignment and resolution','Taking a ticket and starting work are separate operations. The API rejects an invalid transition with HTTP 409. It requires a resolution summary and returns HTTP 422 if none exists. After resolution the client can close the ticket or return it to work.',ticket)
pic('resolution',14,119,680,399)
txt('Typical workflow',713,148,235,42,20,True,G)
line(723,224,723,374,B,2)
for j,t in enumerate(['Open','In progress','Resolved','Closed']):
 rect(717,218+50*j,12,12,B,True);txt(t,746,205+50*j,184,38,18,True)
txt('Clients can reopen a resolved ticket if the issue persists.',711,404,215,85,16,False,M)
sep(3,'The next slides connect the design to the running application. I will show the same demonstration records from three different perspectives.')
logos='\nLogo files from https://github.com/devicons/devicon/tree/master/icons/'
slide('Backend architecture','FastAPI routes pass requests to service functions. Repositories use SQLAlchemy to store business data in PostgreSQL. The knowledge pipeline prepares separate document embeddings for retrieval in ChromaDB. Docker Compose runs the local services.','README.md\napps/backend/requirements.txt\ndocker-compose.yml'+logos)
def tech(items):
 for i,(k,label,task) in enumerate(items):
  x=36+i*179;pic(k,x+37,147,92,79);mid(label,x,238,172,35,20,True);mid(task,x,274,172,44,16,False,M)
tech([('python','Python','Service logic'),('fastapi','FastAPI','HTTP endpoints'),('postgresql','PostgreSQL','Ticket records'),('docker','Docker','Local deployment'),('pytest','pytest','Automated tests')])
for i,(a,b) in enumerate([('React client','HTTP requests'),('FastAPI','Services and repositories'),('Data stores','PostgreSQL and ChromaDB')]):
 x=42+i*305
 if i<2:line(x+251,405,x+305,405,G,2)
 rect(x,356,255,98);mid(a,x,365,255,34,20,True,G);mid(b,x,401,255,38,15)
slide('Frontend technologies','React Router selects pages based on the current session. The API client sends authenticated requests and handles token renewal. Vitest and Testing Library cover interface behavior.','apps/frontend/package.json\napps/frontend/src/app/router.tsx\napps/frontend/src/services/api-client.ts'+logos)
tech([('react','React','User interfaces'),('typescript','TypeScript','Static typing'),('vitejs','Vite','Build tooling'),('tailwindcss','Tailwind CSS','Page styling'),('vitest','Vitest','Component tests')])
line(86,352,874,352,gold)
mid('React Router directs each user to the appropriate workspace.',55,375,850,46,22,True)
mid('The API checks permissions for every protected operation.',40,421,880,38,18,False,M)
slide('Authentication and access control','The server checks the password hash and account status. It issues a JWT access token and stores a hash of the refresh token. Role checks on the API remain authoritative even if a user enters a URL directly.','apps/backend/app/core/security.py\napps/backend/app/services/auth_service.py\n'+ticket)
flow(['Sign-in','Session','Authorization'],['The API verifies the password and checks that the account is active.','The client uses a JWT access token and can request a new one.','The service checks the role and the user’s relationship to the ticket.'],241)
line(65,392,895,392,'E8D8BD')
mid('A client can read only their own tickets. A technician can read\nunassigned tickets and those assigned to them.',45,409,870,74,19,True,G)
def view(title,img,heading,detail,note,source='apps/frontend/src/app/router.tsx'):
 slide(title,note,source+'\nPlaywright capture of the local SageCare application with synthetic data.\nassets/'+img+'.png')
 pic(img,23,129,684,385)
 txt(heading,733,199,205,65,21,True,G)
 txt(detail,733,253,194,146,17,False,K)
view('Sign-in','login','One entry point','The active account determines which workspace opens after sign-in.','All three roles use this page. The API validates the credentials before the router opens the corresponding workspace.')
view('Client dashboard','client-dashboard','Six support tickets','Two tickets are open, one is in progress, one needs a reply and two are resolved.','These are demonstration records. The client can identify a request waiting for a reply without opening each ticket.')
view('Creating and tracking a ticket','client-new','Issue details','The client describes the problem, adds a product or category and can attach a file.','The form requires a title and description. After creation, the application opens the ticket detail page, where the client can follow messages and status changes.','apps/frontend/src/pages/client/ClientNewTicketPage.tsx')
view('Technician workspace','technician-assigned','Assigned tickets','The technician can filter the queue by status or priority and identify requests waiting for a client reply.','The assigned queue contains four of the six demonstration tickets. The VAT discrepancy is in progress, while access to the sales journal requires a reply. The other two assigned tickets have resolutions.',ticket)
slide('Document search and the AI assistant','This archived session shows an answer to Sage error 006 with references. Retrieval uses multilingual embeddings and ChromaDB. The screenshot demonstrates the interface. The audit found an outdated index, and this presentation does not establish answer accuracy or current provider availability.',audit+'\nrapport_latex/figures/screenshots/assistant-technicien-anonymise.pdf\nservices/knowledge_pipeline/README.md')
img=s.shapes.add_picture('assets/assistant.png',Pt(22),Pt(153),Pt(668),Pt(296))
img.crop_top=.08
textpair('Source links','The assistant cites articles so users can check the proposed steps.',714,149,218,16)
textpair('Validation gap','The audit found 376 indexed passages against 704 prepared passages.',714,313,220,16)
mid('Archived demonstration from the internship report',33,478,646,30,14,False,M)
view('Administrator dashboard','admin-dashboard','Queue overview','Administrators can compare ticket status across clients and identify work that still needs an owner.','The demonstration contains one client, so the totals match the client dashboard. The administrator can also view the full queue and assign tickets to technicians.')
view('User management and supervision','admin-users','Account controls','Administrators can add users, review account status and change roles. The audit log records sensitive actions.','The three demonstration accounts use reserved example.org addresses. The service prevents deactivation of the last active administrator. Audit logs provide a separate review trail.','apps/backend/app/services/user_service.py\napps/backend/app/services/audit_service.py')
slide('Automated tests and build results','The recorded run on 1 September 2026 covered four suites. Of 367 tests, 356 passed and 11 were skipped. The TypeScript check and Vite build succeeded. Bundle size is a build metric. It does not measure API latency under load.',audit)
txt('Test run on 1 September 2026',48,140,560,40,21,True)
for i,(label,num,sk) in enumerate([('Frontend',157,0),('Backend',133,10),('Pipeline',55,1),('Cross-project',11,0)]):
 y=209+53*i;txt(label,50,y,127,29,16,True);rect(179,y+3,num*2,22,'B89A37')
 if sk:rect(179+num*2,y+3,sk*2,22,'D58160')
 txt(str(num)+('  +  '+str(sk) if sk else ''),190+(num+sk)*2,y,97,28,15,True)
for i,(v,c) in enumerate([('356 passed','B89A37'),('11 skipped','D58160')]):
 rect(53+i*164,444,15,15,c);txt(v,77+i*164,433,154,34,16,True)
txt('0 failed',390,433,125,34,16,True)
line(590,151,590,470,'E8D8BD')
textpair('Build time','Vite completed the production build in 38.27 seconds.',626,154,281,17)
textpair('Bundle size','The 753.35 kB JavaScript bundle exceeded the 500 kB warning threshold.',626,293,279,17)
txt('TypeScript found no errors.',626,425,294,48,16,True,G)
sep(4,'I will close with what I learned from implementing the workflow and the checks that still matter before wider use.')
slide('Internship outcomes','The most instructive part of the internship was translating responsibilities into rules the server enforces. The knowledge pipeline also showed why document preparation and retrieval quality need separate checks.',ticket+'\n'+audit,True)
textpair('A complete ticket workflow','I connected the client’s report to assignment, technical discussion, resolution and client review.',64,146,805,20)
textpair('Business rules in the API','I implemented role checks and status transitions so that only an authorized user can move a ticket forward.',64,264,805,20)
textpair('A lesson from document retrieval','I learned to verify the search index separately from the source articles. A valid dataset can still feed an outdated index.',64,384,813,19)
slide('Priorities for further work','I would first align the index with the validated passages and check the manifest. Then I would have technicians evaluate retrieval relevance and citation accuracy. Finally, I would measure response times under load and investigate the bundle warning.',audit)
flow(['Rebuild the index','Evaluate answers','Measure performance'],['Match the indexed passages to the validated dataset and verify the manifest.','Ask technicians to rate answer accuracy and check each citation.','Measure API latency under load and reduce the bundle size.'],265)
mid('The first priority is to verify which documents the assistant can retrieve.',30,423,900,58,19,True,G)
new('Thank you for your attention. I welcome your questions about the ticket workflow, the architecture or the evaluation of the assistant.',bg=B)
txt('Thank you',74,157,828,115,81,True,W)
txt('Questions and discussion',81,286,810,66,34,False,W)
assert len(P.slides)==33
P.save('SageCare-Soutenance.pptx')
