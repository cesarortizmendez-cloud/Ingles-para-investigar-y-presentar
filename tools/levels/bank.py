"""Banco de preguntas tipo TOEIC Listening & Reading, por nivel MCER (A1…C1).

Formatos (inspirados en las partes del examen, no copiados de él):
  Listening  · "pregunta-respuesta": se oye una pregunta y tres respuestas (A, B, C), sin texto en pantalla.
             · "conversación": diálogo entre dos personas; la pregunta y 4 opciones aparecen escritas.
             · "charla": una persona habla (anuncio, mensaje, presentación); pregunta y 4 opciones escritas.
  Reading    · "oración": oración con un espacio en blanco y 4 opciones.
             · "texto": texto breve con un espacio en blanco.
             · "lectura": texto breve (aviso, correo, informe) y una pregunta de comprensión.

Cada pregunta: (tipo, contenido, pregunta, opciones, índice_correcto, explicación en español).
Voces: "Mujer" (f) y "Hombre" (m).
"""

L = {}   # nivel → preguntas de Listening
R = {}   # nivel → preguntas de Reading

# ============================================================ LISTENING
L["A1"] = [
    ("pregunta-respuesta", [("Mujer", "What's your name?")], None,
     ["My name is Carlos.", "I'm fine, thanks.", "It's on the table."], 0, "Pregunta por el nombre → «My name is…»."),
    ("pregunta-respuesta", [("Hombre", "Where are you from?")], None,
     ["I'm twenty.", "I'm from Peru.", "Yes, I am."], 1, "«Where are you from?» pregunta el origen."),
    ("pregunta-respuesta", [("Mujer", "How are you today?")], None,
     ["Very well, thank you.", "It's Monday.", "At the office."], 0, "«How are you?» se responde con cómo estás."),
    ("conversación", [("Hombre", "Excuse me, what time is it?"), ("Mujer", "It's ten o'clock."), ("Hombre", "Thank you.")],
     "What time is it?", ["Two o'clock", "Ten o'clock", "Twelve o'clock", "Seven o'clock"], 1, "La mujer dice «It's ten o'clock»."),
    ("conversación", [("Mujer", "Is this your bag?"), ("Hombre", "No, it isn't. My bag is black.")],
     "What color is the man's bag?", ["Red", "Blue", "Black", "White"], 2, "«My bag is black»."),
    ("charla", [("Mujer", "Hello. My name is Laura. I am a teacher. I work at a school in Boston. I have two children.")],
     "What is Laura's job?", ["She is a doctor.", "She is a teacher.", "She is a student.", "She is a driver."], 1, "«I am a teacher»."),
    ("charla", [("Hombre", "Welcome to the hotel. Breakfast is from seven to nine. The restaurant is on the first floor.")],
     "Where is the restaurant?", ["On the first floor", "On the second floor", "Next to the hotel", "In room nine"], 0,
     "«The restaurant is on the first floor»."),
]

L["A2"] = [
    ("pregunta-respuesta", [("Hombre", "When does the meeting start?")], None,
     ["In room four.", "At two thirty.", "With the manager."], 1, "«When» pregunta por el momento → una hora."),
    ("pregunta-respuesta", [("Mujer", "Would you like some coffee?")], None,
     ["Yes, please. With milk.", "It's very expensive.", "I like the office."], 0, "Un ofrecimiento se acepta con «Yes, please»."),
    ("pregunta-respuesta", [("Hombre", "Did you send the email to the client?")], None,
     ["Yes, I sent it this morning.", "No, it's a new client.", "The email is long."], 0, "Pregunta en pasado con did → respuesta sobre si lo envió."),
    ("conversación", [("Mujer", "I'm going to the post office. Do you need anything?"), ("Hombre", "Yes, can you buy some stamps for me?"),
                       ("Mujer", "Sure. How many?"), ("Hombre", "Ten, please.")],
     "What does the man want?", ["Some envelopes", "Ten stamps", "A map", "A package"], 1, "Pide estampillas (stamps): diez."),
    ("conversación", [("Hombre", "The printer on this floor isn't working."),
                       ("Mujer", "Use the one on the third floor. It's next to the kitchen.")],
     "Where is the other printer?", ["In the kitchen", "On the first floor", "Next to the kitchen on the third floor", "In the manager's office"], 2,
     "«On the third floor… next to the kitchen»."),
    ("charla", [("Mujer", "Attention, passengers. The train to Chicago is ten minutes late. It will leave from platform four at nine fifteen. We are sorry for the delay.")],
     "When will the train leave?", ["At nine o'clock", "At nine fifteen", "At ten fifteen", "At four o'clock"], 1, "«It will leave… at nine fifteen»."),
    ("charla", [("Hombre", "Hi, this is Paul from the bookstore. The book you ordered is here. You can pick it up any day this week before six p.m.")],
     "Why is Paul calling?", ["To cancel an order", "To say a book has arrived", "To ask for payment", "To change the store hours"], 1,
     "«The book you ordered is here» = llegó el libro."),
]

L["B1"] = [
    ("pregunta-respuesta", [("Mujer", "Why was the flight delayed?")], None,
     ["Because of the bad weather.", "At gate twelve.", "It was a long flight."], 0, "«Why» pide una razón → «Because…»."),
    ("pregunta-respuesta", [("Hombre", "Have you finished the sales report yet?")], None,
     ["I sold three cars.", "Almost. I'll send it this afternoon.", "Yes, the report was in March."], 1,
     "«Have you finished… yet?» pregunta si ya terminó: «Casi, lo envío esta tarde»."),
    ("pregunta-respuesta", [("Mujer", "Should we take a taxi or walk to the conference center?")], None,
     ["Let's walk. It's only five minutes.", "The conference is about marketing.", "I took a taxi yesterday."], 0,
     "Pregunta con dos alternativas: la respuesta elige una."),
    ("conversación", [("Hombre", "Hi, Susan. Are you coming to the training session on Thursday?"),
                       ("Mujer", "I'd like to, but I have a meeting with a supplier at the same time."),
                       ("Hombre", "They're recording it, so you can watch it later."), ("Mujer", "Great, I'll do that.")],
     "What will the woman probably do?", ["Cancel the meeting", "Watch a recording of the session", "Lead the training session", "Call the supplier"], 1,
     "«I'll do that» se refiere a ver la grabación."),
    ("conversación", [("Mujer", "Our team needs a bigger room for the workshop. Twenty people have signed up."),
                       ("Hombre", "Room B holds thirty, but it's booked in the morning."),
                       ("Mujer", "Then let's move the workshop to the afternoon.")],
     "Why does the woman want to change rooms?", ["The room is too noisy", "More people registered than expected", "The projector is broken", "The workshop is canceled"], 1,
     "«Twenty people have signed up»: se inscribieron más personas."),
    ("charla", [("Hombre", "Good morning, everyone. Before we start, a quick reminder: the parking lot will be closed for repairs next week. Please use the public garage on Oak Street. The company will pay for your parking if you keep your receipts.")],
     "What are employees asked to do?", ["Work from home", "Keep their parking receipts", "Repair the parking lot", "Arrive earlier"], 1,
     "La empresa paga el estacionamiento si guardan las boletas (receipts)."),
    ("charla", [("Mujer", "Thank you for calling Green Energy Solutions. Our office is currently closed. Our business hours are Monday to Friday, eight a.m. to five p.m. If you are calling about a power outage, please press one to speak to a technician.")],
     "Why would a caller press one?", ["To leave a message", "To report a power outage", "To change an appointment", "To hear the business hours"], 1,
     "«If you are calling about a power outage, please press one»."),
]

L["B2"] = [
    ("pregunta-respuesta", [("Hombre", "Wouldn't it be cheaper to ship the samples by sea?")], None,
     ["Yes, but they wouldn't arrive in time.", "The samples are very good.", "I saw the sea last summer."], 0,
     "Acepta que es más barato, pero da un problema: no llegarían a tiempo."),
    ("pregunta-respuesta", [("Mujer", "Who's responsible for approving the budget changes?")], None,
     ["The changes were approved yesterday.", "That would be the finance director.", "It's a large budget."], 1,
     "«Who» pide una persona o cargo."),
    ("pregunta-respuesta", [("Hombre", "I didn't realize the deadline had been moved up.")], None,
     ["Yes, it's now this Friday instead of next week.", "The line is moving slowly.", "I'll move the desk later."], 0,
     "«Moved up» = adelantado; la respuesta confirma la nueva fecha. Las otras juegan con la palabra «move»."),
    ("conversación", [("Mujer", "The survey results show that customers like the new design, but they find the app slow."),
                       ("Hombre", "That matches what the support team has been hearing. Should we delay the launch?"),
                       ("Mujer", "Not necessarily. If the developers can fix the loading time in two weeks, we can keep the date.")],
     "What does the woman suggest?", ["Changing the design", "Delaying the launch indefinitely",
                                       "Keeping the launch date if a problem is fixed in time", "Hiring a new support team"], 2,
     "Condición: si arreglan la carga en dos semanas, se mantiene la fecha."),
    ("conversación", [("Hombre", "I've reviewed the contract, and the delivery terms are fine, but the penalty clause worries me."),
                       ("Mujer", "You mean the fee if we're late?"),
                       ("Hombre", "Exactly. Five percent per day is far above the industry standard."),
                       ("Mujer", "I'll ask them to reduce it before we sign.")],
     "What concerns the man?", ["The delivery terms", "The amount of the late fee", "The length of the contract", "The signing date"], 1,
     "Le preocupa la multa por atraso (5 % por día)."),
    ("charla", [("Mujer", "In today's session we'll look at why our pilot program exceeded expectations. Although we expected modest savings, energy use per unit fell by twelve percent. However, most of that reduction came from a single site, so we need more data before we roll the program out nationwide.")],
     "Why does the speaker want more data?", ["The savings were smaller than expected", "The results came mainly from one site",
                                               "The program was too expensive", "Energy use increased"], 1,
     "«Most of that reduction came from a single site»."),
    ("charla", [("Hombre", "Before you submit your expense reports, note that the policy has changed. Receipts are now required for any amount over twenty-five dollars, not fifty as before. Reports without receipts will be returned, which may delay your reimbursement.")],
     "What has changed?", ["The deadline for reports", "The amount that requires a receipt", "The reimbursement method", "The person who approves reports"], 1,
     "Antes se pedía boleta sobre 50 dólares; ahora sobre 25."),
]

L["C1"] = [
    ("pregunta-respuesta", [("Mujer", "Given the turnout, I'd hardly call the conference a failure.")], None,
     ["True, attendance was higher than last year.", "I failed to turn off the lights.", "The conference room is on the right."], 0,
     "«Hardly a failure» = no fue un fracaso; se responde estando de acuerdo con un dato de asistencia."),
    ("pregunta-respuesta", [("Hombre", "Had we known about the merger, we'd have priced the contract differently.")], None,
     ["We knew the price was correct.", "Well, nobody outside the board was told until Monday.", "The contract has two different prices."], 1,
     "Condicional irreal en pasado: no lo sabían; la respuesta explica por qué nadie lo sabía."),
    ("pregunta-respuesta", [("Mujer", "Isn't the proposal still subject to legal review?")], None,
     ["Only the budget section; the rest has been cleared.", "The subject is renewable energy.", "I reviewed a movie yesterday."], 0,
     "«Subject to review» = pendiente de revisión; las otras juegan con «subject» y «review»."),
    ("conversación", [("Hombre", "The reviewers liked the methodology, but they're questioning whether our sample is representative."),
                       ("Mujer", "That's fair. We only included firms that volunteered, which may bias the results toward better-managed companies."),
                       ("Hombre", "So should we collect more data?"),
                       ("Mujer", "Ideally, but for this revision it might be enough to acknowledge the limitation and temper our conclusions.")],
     "What does the woman propose for the revision?", ["Collecting data from new firms immediately", "Rejecting the reviewers' comments",
                                                         "Recognizing the bias and moderating the conclusions", "Changing the methodology entirely"], 2,
     "«Acknowledge the limitation and temper our conclusions» = reconocer el sesgo y moderar las conclusiones."),
    ("conversación", [("Mujer", "I've been asked to cut fifteen percent from the department's budget."),
                       ("Hombre", "Across the board, or can you choose where?"),
                       ("Mujer", "It's up to me, which is both a relief and a burden. I'd rather postpone the equipment upgrade than reduce staff training."),
                       ("Hombre", "Postponing upgrades usually costs more in the long run, though.")],
     "What does the man imply?", ["Staff training should be cut instead", "Delaying the upgrade may be more expensive later",
                                   "The budget cut is unfair", "The equipment is already new"], 1,
     "«Costs more in the long run» = a la larga sale más caro postergar."),
    ("charla", [("Hombre", "While the correlation between night shifts and energy use is robust, I'd caution against reading it as causal. Night shifts in our sample also tended to run older machines, and that confound alone could account for much of the difference. A controlled trial, rotating machines across shifts, would allow us to disentangle the two.")],
     "What is the speaker's main point?", ["Night shifts definitely cause higher energy use", "Older machines are never used at night",
                                            "The evidence does not yet prove a causal effect", "The trial has already been completed"], 2,
     "Advierte no leer la correlación como causalidad por un factor de confusión (máquinas antiguas)."),
    ("charla", [("Mujer", "Our quarterly results were, on the face of it, disappointing: revenue was flat. Yet beneath that figure, subscription income grew by nine percent, offsetting a steep decline in one-time hardware sales, precisely the shift our strategy called for.")],
     "How does the speaker view the results?", ["As a clear failure of the strategy", "As consistent with the intended change in business model",
                                                 "As caused only by hardware sales", "As impossible to interpret"], 1,
     "Bajo la cifra plana, crecen las suscripciones: justo el cambio que buscaba la estrategia."),
]

# ============================================================ READING
R["A1"] = [
    ("oración", "My brother ____ a doctor.", None, ["is", "are", "am", "be"], 0, "my brother = he → is."),
    ("oración", "There ____ two windows in the room.", None, ["is", "are", "be", "am"], 1, "Plural → there are."),
    ("oración", "I have a meeting ____ Monday.", None, ["in", "at", "on", "to"], 2, "Días de la semana → on."),
    ("oración", "She ____ coffee every morning.", None, ["drink", "drinks", "drinking", "to drink"], 1, "she + presente simple → -s."),
    ("lectura", "OFFICE HOURS\nMonday to Friday: 9:00 – 5:00\nSaturday: 9:00 – 12:00\nSunday: Closed",
     "When is the office closed?", ["Monday", "Friday", "Saturday", "Sunday"], 3, "«Sunday: Closed»."),
    ("lectura", "Hi Tom,\nI am at the café on Main Street. I am at a table near the window. See you soon!\nAna",
     "Where is Ana?", ["At home", "At a café", "At the office", "At the station"], 1, "«I am at the café on Main Street»."),
    ("texto", "Hello everyone,\nWe ____ a meeting tomorrow at 10:00. Please come to room 3.\nThanks, Mark", None,
     ["has", "have", "having", "is"], 1, "we → have."),
]

R["A2"] = [
    ("oración", "Yesterday we ____ the new office.", None, ["visit", "visited", "visiting", "visits"], 1, "yesterday → pasado: visited."),
    ("oración", "The train is ____ than the bus.", None, ["fast", "faster", "fastest", "more fast"], 1, "Comparativo de adjetivo corto: -er + than."),
    ("oración", "Can you help me ____ this box?", None, ["carry", "carries", "carried", "carrying"], 0, "help + persona + verbo base."),
    ("oración", "Mr. Brown is busy. He ____ to a client right now.", None, ["talk", "is talking", "talks", "talked"], 1,
     "«right now» → presente continuo."),
    ("texto", "Hi team,\nThe kitchen will be closed on Friday ____ cleaning. Please take your food home on Thursday.", None,
     ["for", "at", "by", "with"], 0, "Motivo → for (cerrada por limpieza)."),
    ("lectura", "FOR RENT: Small office near the train station. 30 m², internet included. $600 per month. Call 555-0187 after 6 p.m.",
     "What is included in the price?", ["Parking", "Internet", "Furniture", "Electricity"], 1, "«internet included»."),
    ("lectura", "Lucas,\nThe printer is out of paper again. I put a new box in the storage room, but I didn't have time to fill the printer. Could you do it before the meeting?\nThanks, Meg",
     "What does Meg ask Lucas to do?", ["Buy paper", "Fix the printer", "Put paper in the printer", "Clean the storage room"], 2,
     "«Could you do it» = llenar la impresora con papel."),
]

R["B1"] = [
    ("oración", "I have worked here ____ 2019.", None, ["for", "since", "from", "during"], 1, "Punto de inicio + presente perfecto → since."),
    ("oración", "If it rains tomorrow, the event ____ inside.", None, ["is held", "will be held", "would hold", "held"], 1,
     "Primer condicional + voz pasiva: will be held."),
    ("oración", "The manager asked us ____ the report by Friday.", None, ["finish", "to finish", "finishing", "finished"], 1,
     "ask + persona + to + verbo."),
    ("oración", "This is the engineer ____ designed the new system.", None, ["which", "who", "whose", "where"], 1, "Persona → who."),
    ("texto", "Dear customers,\nOur store will be closed next Monday due to a public holiday. ____, our online shop will remain open as usual.", None,
     ["However", "Because", "Therefore", "Unless"], 0, "Contraste (cerrada / abierta) → However."),
    ("lectura", "To: All staff\nFrom: Human Resources\nStarting next month, employees may work from home up to two days per week. Requests must be approved by your supervisor at least one week in advance. This policy does not apply to staff in the customer service center.",
     "Who cannot work from home under the new policy?", ["Supervisors", "New employees", "Customer service center staff", "Human Resources staff"], 2,
     "«does not apply to staff in the customer service center»."),
    ("lectura", "Thank you for registering for the Energy Efficiency Workshop on May 12. Please note that the venue has changed from the Grand Hotel to the City Conference Center, a five-minute walk from Central Station. The schedule remains the same.",
     "What has changed?", ["The date", "The location", "The schedule", "The topic"], 1, "«the venue has changed» = cambió el lugar."),
]

R["B2"] = [
    ("oración", "The new software is expected to ____ processing time by half.", None, ["reduce", "decline", "lower down", "fall"], 0,
     "reduce + objeto (reducir algo); decline y fall no llevan objeto."),
    ("oración", "Had the shipment arrived on time, we ____ the order.", None,
     ["would complete", "would have completed", "will have completed", "completed"], 1, "Tercer condicional (invertido): would have + participio."),
    ("oración", "All applications must be submitted ____ the end of the month.", None, ["until", "by", "on", "since"], 1,
     "Plazo límite → by."),
    ("oración", "The results were ____ different from what the team had predicted.", None,
     ["significant", "significance", "significantly", "signify"], 2, "Modifica a un adjetivo (different) → adverbio."),
    ("texto", "We are writing to inform you that your subscription will expire on June 30. To avoid any interruption in service, we recommend ____ it before that date.", None,
     ["renew", "to renew", "renewing", "renewed"], 2, "recommend + -ing."),
    ("lectura", "Dear Dr. Rojas,\nThank you for submitting your manuscript. The reviewers found the topic relevant and the data collection rigorous. However, they recommend clarifying how the sawmills were selected and shortening the literature review. Please submit a revised version within 30 days, along with a letter responding to each comment.",
     "What is NOT requested?", ["Clarifying how the sawmills were selected", "Shortening the literature review", "Collecting more data", "A letter responding to the comments"], 2,
     "Nadie pide más datos; la recolección se considera rigurosa."),
    ("lectura", "The maintenance team will upgrade the building's electrical system this weekend. Power will be interrupted on Saturday from 8 a.m. to 2 p.m. Employees who need to work during this period are asked to use the east building, where power will not be affected. Please shut down all computers before leaving on Friday.",
     "What should employees do on Friday?", ["Move to the east building", "Turn off their computers", "Contact the maintenance team", "Work from home"], 1,
     "«shut down all computers before leaving on Friday»."),
]

R["C1"] = [
    ("oración", "Not only ____ the deadline, but they also exceeded the client's expectations.", None,
     ["they met", "did they meet", "they did meet", "met they"], 1, "Tras «Not only» al inicio hay inversión: did they meet."),
    ("oración", "The committee's decision was ____ by a lack of reliable data.", None,
     ["hampered", "enhanced", "prompted", "alleviated"], 0, "La falta de datos confiables dificulta (hampers) la decisión."),
    ("oración", "The proposal, ____ merits are widely acknowledged, still faces opposition from investors.", None,
     ["which", "whose", "that", "whom"], 1, "Posesivo relativo: cuyos méritos → whose."),
    ("oración", "The findings should be interpreted with caution, ____ the small sample size.", None,
     ["given", "despite", "whereas", "unless"], 0, "given = considerando (la muestra pequeña es la razón de la cautela)."),
    ("texto", "Although the pilot yielded promising results, its findings cannot be ____ to larger facilities without further testing.", None,
     ["generalized", "generated", "generous", "general"], 0, "generalize to = extender las conclusiones a otros casos."),
    ("lectura", "Previous studies have attributed higher nocturnal energy consumption primarily to lower ambient temperatures. Our analysis of three sawmills suggests a more nuanced picture: once machine age is controlled for, the temperature effect diminishes considerably, implying that equipment allocation across shifts may be the dominant factor.",
     "What does the passage suggest?", ["Temperature is the only cause of higher energy use at night", "Machine age may explain more of the difference than temperature",
                                         "Night shifts use less energy than day shifts", "Previous studies controlled for machine age"], 1,
     "Al controlar la edad de las máquinas, el efecto de la temperatura disminuye."),
    ("lectura", "While remote work has been credited with boosting productivity, the evidence is far from conclusive. Many of the studies cited rely on self-reported measures, which tend to overstate performance, and few account for the fact that employees who choose to work remotely may differ systematically from those who do not.",
     "What is the author's main criticism?", ["Remote work reduces productivity", "The studies' methods may bias their conclusions",
                                               "Employees dislike remote work", "Self-reported measures are always false"], 1,
     "Critica el método: autorreportes y autoselección pueden sesgar los resultados."),
]

# ============================================================ pruebas
TESTS = {
    "ubicacion": {"title": "Prueba de ubicación", "levels": ["A1", "A2", "B1", "B2", "C1"], "per_level": 3, "minutes": 30,
                  "intro": "Mide tu nivel actual de Listening y Reading para recomendarte por dónde empezar. Las preguntas van de lo más fácil a lo más difícil: es normal no saber las últimas."},
    "salida-base20": {"title": "Prueba de nivel A2 (cierre de A1 y A2)", "levels": ["A1", "A2", "B1"], "per_level": 4, "minutes": 30,
                      "section": "A2", "target": "A2",
                      "intro": "Comprueba si alcanzaste el nivel A2, la meta de los capítulos de A1 y A2."},
    "salida-plan40": {"title": "Prueba de nivel B1", "levels": ["A2", "B1", "B2"], "per_level": 4, "minutes": 30,
                      "section": "B1", "target": "B1",
                      "intro": "Comprueba si alcanzaste el nivel B1, la meta de los capítulos de B1."},
    "nivel-b2": {"title": "Prueba de nivel B2", "levels": ["B1", "B2", "C1"], "per_level": 4, "minutes": 30,
                 "section": "B2", "target": "B2",
                 "intro": "Comprueba si alcanzaste el nivel B2, la meta de los capítulos de B2."},
}
