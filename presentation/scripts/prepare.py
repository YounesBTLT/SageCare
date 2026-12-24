from pathlib import Path
import subprocess,pymupdf as pdf,shutil
from PIL import Image
D=Path('presentation/diagrams')
A=Path('presentation/assets')
for f in Path('rapport_latex/figures/logos').glob('*.png'):shutil.copy(f,A)
def uml(n,s):
 (D/(n+'.puml')).write_text("""@startuml
skinparam shadowing false
skinparam defaultFontName Arial
skinparam defaultFontSize 20
skinparam ArrowFontSize 18
skinparam ArrowColor #715524
skinparam BackgroundColor white
skinparam BorderColor #947234
skinparam sequenceParticipantBackgroundColor #FFF3D8
skinparam ClassBackgroundColor #FFF9ED
skinparam usecaseBackgroundColor #FFF9ED
skinparam classAttributeIconSize 0
"""+s+'\n@enduml',encoding='utf8')
uml('roles','''left to right direction
actor Client as C
actor Technician as T
actor Administrator as A
rectangle SageCare {
 (Create and track a ticket) as U
 (Consult the assistant) as R
 (Take an open ticket) as W
 (Record a resolution) as S
 (Assign a technician) as B
 (Manage users and review logs) as L
}
C -- U
C -- R
T -- R
T -- W
T -- S
A -- B
A -- L''')
uml('classes','''hide methods
skinparam nodesep 135
skinparam ranksep 95
hide circle
class User {
 id : int
 email : str
 role : UserRole
}
class Ticket {
 reference : str
 status : TicketStatus
 priority : TicketPriority
 resolution_summary : str [0..1]
}
class TicketMessage {
 content : str
 author_id : int
}
class TicketHistory {
 event_type : TicketHistoryEventType
 is_public : bool
}
User "1" -right- "0..*" Ticket : opens
User "0..1" -- "0..*" Ticket : handles
Ticket "1" -down- "0..*" TicketHistory : records
Ticket "1" -right- "0..*" TicketMessage : contains
User "1" -- "0..*" TicketMessage : writes''')
uml('creation','''actor Client
participant "React form" as UI
participant FastAPI as API
participant ticket_service as S
database PostgreSQL as DB
Client -> UI : Submit issue details
UI -> API : POST /api/v1/tickets
API -> S : create_ticket(session, actor, values)
S -> S : Check client role
S -> DB : Get next reference number
S -> DB : Insert OPEN ticket with MEDIUM priority
S -> DB : Record creation and notifications
S -> DB : Commit
S --> API : Ticket
API --> UI : 201 Created, TicketRead
UI --> Client : Display ticket reference''')
uml('resolution','''actor Technician as T
participant "API /tickets/{id}" as A
participant ticket_service as S
database PostgreSQL as D
T -> A : POST /take
A -> S : take_ticket()
S -> D : Lock ticket and assign technician
T -> A : PATCH /status (IN_PROGRESS)
A -> S : change_status()
S -> D : Save status and history
T -> A : POST /resolve (summary)
A -> S : change_status(RESOLVED)
S -> S : Check assignee, transition and summary
S -> D : Store resolution, history and notifications
S --> A : Updated ticket
A --> T : 200 OK, TicketRead''')
jar='tmp/uml-tools/plantuml-1.2026.8.jar'
for fmt in ['-tsvg','-tpng']:
 subprocess.run(['java','-jar',jar,fmt,'-Sdpi=180' if fmt=='-tpng' else '-Sdpi=96',str(D)],check=True)


