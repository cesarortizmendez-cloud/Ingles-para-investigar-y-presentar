"""Guías propias para canciones clásicas con video oficial (sin letra: solo título, tema, palabras sueltas,
una nota de gramática y una tarea de escucha). El video se enlaza por su ID verificado (verified_ids.txt).

Formato: "Título exacto como en verified_ids.txt": (about, words, grammar, task)
  words = "inglés=español; inglés=español; …"  (palabras sueltas o colocaciones cortas, no versos)
"""

CLASSIC = {
    # ------------------------------------------------------------------ A1
    "Hello, Goodbye": (
        "Canción de The Beatles (1967) construida casi entera con opuestos: sí/no, alto/bajo, hola/adiós.",
        "hello=hola; goodbye=adiós; yes=sí; no=no; stop=parar; go=ir; high=alto; low=bajo",
        "Opuestos básicos: yes/no, stop/go, high/low, hello/goodbye. Aprende las palabras en parejas.",
        "Anota cada par de opuestos que reconozcas. ¿Cuántos encuentras?"),
    "ABC": (
        "Éxito de The Jackson 5 (1970) que compara el amor con aprender el abecedario y a contar.",
        "easy=fácil; letters=letras; school=escuela; teacher=profesor/a; learn=aprender; count=contar",
        "Las letras A, B, C y los números 1, 2, 3 en inglés: escucha cómo se pronuncian rápido y unidos.",
        "Escucha el coro: ¿qué letras y qué números se repiten?"),
    "Englishman in New York": (
        "Sting (1987) canta sobre un inglés que vive en Nueva York y se siente extranjero por sus costumbres.",
        "Englishman=inglés (hombre); alien=extranjero; legal=legal; tea=té; coffee=café; toast=tostada",
        "Nacionalidades: English, American, Chilean, Spanish… En inglés van siempre con mayúscula.",
        "¿Qué bebida prefiere el protagonista: té o café? Escucha la primera estrofa."),
    "We Are Family": (
        "Himno disco de Sister Sledge (1979) sobre la unión de una familia de hermanas.",
        "family=familia; sisters=hermanas; together=juntos/as; all=todos/as; get up=levantarse; sing=cantar",
        "El verbo to be en plural: we are (nosotros somos/estamos). Contracción: we're.",
        "Cuenta cuántas veces escuchas «family» en el coro."),
    "Hello": (
        "Balada de Lionel Richie (1984): alguien llama por teléfono y no se atreve a confesar su amor.",
        "hello=hola; looking for=buscar; phone=teléfono; door=puerta; smile=sonrisa; love=amor",
        "Preguntas simples con to be: «Is it you?», «Are you there?». El verbo va antes del sujeto.",
        "Escucha el comienzo del coro: ¿qué pregunta hace el cantante?"),
    "Friday I'm in Love": (
        "The Cure (1992): una canción alegre que recorre los días de la semana hasta llegar al viernes.",
        "Monday=lunes; Tuesday=martes; Wednesday=miércoles; Thursday=jueves; Friday=viernes; Saturday=sábado; Sunday=domingo",
        "Días de la semana con mayúscula. «On Monday» = el lunes (con la preposición on).",
        "Ordena los días en el orden en que los oyes en la canción."),
    "She Works Hard for the Money": (
        "Donna Summer (1983) canta sobre una mujer que trabaja muchísimo y merece un mejor trato.",
        "work=trabajar; hard=duro, mucho; money=dinero; job=trabajo; tired=cansada; treat=tratar",
        "Tercera persona: she works (con -s). Compara: I work / she works.",
        "¿Cuántas veces escuchas «works»? Fíjate en la -s final."),
    "Banana Pancakes": (
        "Jack Johnson (2005): un día de lluvia para quedarse en casa preparando panqueques de plátano.",
        "banana=plátano; pancakes=panqueques; rain=lluvia; stay=quedarse; weekend=fin de semana; wake up=despertar",
        "Comida contable: pancakes (con -s plural). Expresión: make pancakes = hacer panqueques.",
        "¿Qué tiempo hace afuera? Escucha y busca palabras del clima."),
    "Here Comes the Sun": (
        "Canción de George Harrison con The Beatles (1969) sobre el final del invierno y la llegada del sol.",
        "sun=sol; winter=invierno; cold=frío; smile=sonrisa; ice=hielo; here comes=aquí viene",
        "El clima: sunny (soleado), cold (frío), warm (templado). «It's sunny today» = hoy está soleado.",
        "¿Qué estación del año se termina? Escucha la primera estrofa."),
    "Eight Days a Week": (
        "The Beatles (1964): el cantante dice que ama tanto que la semana se le queda corta.",
        "eight=ocho; day=día; week=semana; love=amar; hold=sostener; need=necesitar",
        "Frecuencia: «a week» = a la semana (eight days a week = ocho días a la semana).",
        "Escucha y anota todos los números que aparecen."),
    # ------------------------------------------------------------------ A2
    "Downtown": (
        "Petula Clark (1964) invita a ir al centro de la ciudad para olvidar los problemas.",
        "downtown=el centro; city=ciudad; lights=luces; traffic=tráfico; movie show=función de cine; go=ir",
        "Lugares de la ciudad y la invitación con imperativo: «go downtown» = ve al centro.",
        "Anota los lugares o cosas de la ciudad que se mencionan."),
    "Money, Money, Money": (
        "ABBA (1976): una mujer que trabaja todo el día sueña con tener mucho dinero.",
        "money=dinero; rich=rico/a; pay=pagar; bills=cuentas; work all day=trabajar todo el día; funny=gracioso",
        "Precios y compras: How much…? / pay the bills = pagar las cuentas.",
        "¿Qué tiene que pagar la cantante? Escucha la primera estrofa."),
    "Leaving on a Jet Plane": (
        "Canción de John Denver popularizada por Peter, Paul and Mary (1969): una despedida en el aeropuerto.",
        "leave=irse, partir; plane=avión; bags=maletas; packed=listas, empacadas; door=puerta; come back=volver",
        "Presente continuo para algo que ocurre ahora o pronto: «I'm leaving» = me voy.",
        "¿Cuándo vuelve el viajero? Escucha si lo sabe o no."),
    "Hotel California": (
        "Eagles (1976): un viajero llega de noche a un hotel misterioso del que no puede salir.",
        "hotel=hotel; room=habitación; check out=dejar el hotel; desert=desierto; night=noche; welcome=bienvenido",
        "Vocabulario de hotel: check in (registrarse), check out (salir), room (habitación).",
        "Escucha el coro: ¿qué palabra de bienvenida oyes al principio?"),
    "Take Me Home, Country Roads": (
        "John Denver (1971): el deseo de volver a casa por los caminos rurales de West Virginia.",
        "home=casa, hogar; road=camino; mountain=montaña; river=río; belong=pertenecer; take me=llévame",
        "Imperativo con pronombre: «take me home» = llévame a casa.",
        "¿Qué elementos del paisaje se mencionan (montañas, ríos…)?"),
    "Yesterday": (
        "Paul McCartney con The Beatles (1965): todo era fácil ayer; hoy los problemas parecen quedarse.",
        "yesterday=ayer; troubles=problemas; far away=lejos; suddenly=de repente; believe=creer; say=decir",
        "Pasado de be: was / were. «I was» = yo era/estaba.",
        "Cada vez que oigas «yesterday», ¿la frase habla del pasado o del presente?"),
    "Summer of '69": (
        "Bryan Adams (1985) recuerda un verano de juventud: la primera guitarra, la banda y los amigos.",
        "summer=verano; guitar=guitarra; band=banda; friends=amigos; best days=mejores días; play=tocar",
        "Pasado simple irregular: got (obtuve), had (tenía), played (tocaba).",
        "Anota los verbos en pasado que puedas reconocer."),
    "Yellow Submarine": (
        "The Beatles (1966): una historia infantil de un submarino amarillo y sus amigos bajo el mar.",
        "yellow=amarillo; submarine=submarino; sea=mar; sailed=navegó; lived=vivió; friends=amigos",
        "Pasado regular con -ed: lived, sailed. Escucha cómo suena la -ed final.",
        "Escucha la primera estrofa: ¿quién vivía en el pueblo donde nació el cantante?"),
    "I Saw Her Standing There": (
        "The Beatles (1963): un chico ve a una chica en un baile y se enamora.",
        "saw=vio; standing=de pie; dance=bailar; heart=corazón; room=sala; seventeen=diecisiete",
        "Pasado irregular: see → saw. Números: seventeen (17).",
        "¿Qué edad tiene la chica? Escucha la primera estrofa."),
    "I'm Gonna Be (500 Miles)": (
        "The Proclaimers (1988): alguien promete caminar 500 millas por la persona que ama.",
        "walk=caminar; miles=millas; wake up=despertar; go out=salir; come home=volver a casa; gonna=going to",
        "Futuro con going to (gonna en lenguaje oral): «I'm gonna be» = voy a estar.",
        "Escucha cuántas veces aparece «gonna» y qué promete el cantante."),
    "I Will Survive": (
        "Gloria Gaynor (1978): tras una ruptura, una mujer decide seguir adelante con fuerza.",
        "survive=sobrevivir; afraid=asustada; strong=fuerte; door=puerta; leave=irse; life=vida",
        "Futuro con will para una decisión firme: «I will survive».",
        "Escucha el coro: ¿qué promesa hace la cantante sobre su futuro?"),
    "Blowin' in the Wind": (
        "Bob Dylan (1963): una serie de preguntas sobre la paz y la libertad, sin respuesta clara.",
        "wind=viento; answer=respuesta; road=camino; man=hombre; sea=mar; how many=cuántos",
        "Preguntas con How many…? (¿cuántos…?) y How long…? (¿cuánto tiempo…?).",
        "Cuenta cuántas preguntas empiezan con «How many»."),
    "Where Is the Love?": (
        "The Black Eyed Peas (2003): preguntas sobre la violencia y el egoísmo del mundo: ¿dónde está el amor?",
        "where=dónde; love=amor; world=mundo; people=gente; wrong=mal; father=padre",
        "Preguntas con wh-: Where…? What…? Why…? El verbo to be va después de la palabra interrogativa.",
        "Escucha el coro: ¿qué otras preguntas acompañan a «where is the love»?"),
    "Don't Worry, Be Happy": (
        "Bobby McFerrin (1988): una canción hecha solo con voces que aconseja no preocuparse.",
        "worry=preocuparse; happy=feliz; trouble=problema; rent=arriendo; double=doble; smile=sonreír",
        "Consejos con imperativo: «Don't worry» (negativo) y «Be happy» (positivo).",
        "Escucha: ¿qué instrumentos oyes? (Pista: todos son voz y silbido)."),
    "What a Wonderful World": (
        "Louis Armstrong (1967): una mirada optimista a las cosas simples de la vida.",
        "trees=árboles; roses=rosas; sky=cielo; friends=amigos; babies=bebés; wonderful=maravilloso",
        "Exclamación: What a + adjetivo + sustantivo: «What a wonderful world!»",
        "Anota los colores que se mencionan."),
    # ------------------------------------------------------------------ D01–D07 (A2)
    "Hello (Adele)": (
        "Adele (2015): una llamada telefónica a alguien del pasado, años después de separarse.",
        "hello=hola; call=llamar; years=años; sorry=lo siento; heal=sanar; other side=otro lado",
        "Saludar por teléfono: «Hello, this is Ana» = hola, habla Ana. «It's me» = soy yo.",
        "Escucha el comienzo: ¿cuáles son las primeras palabras?"),
    "Let It Be": (
        "The Beatles (1970): un mensaje de calma ante los momentos difíciles.",
        "trouble=problema; times=tiempos; wisdom=sabiduría; answer=respuesta; light=luz; let it be=déjalo ser",
        "Imperativo con let: «let it be» = déjalo estar, acéptalo.",
        "Cuenta cuántas veces escuchas «let it be» en el coro."),
    "9 to 5": (
        "Dolly Parton (1980) canta sobre la jornada laboral de 9 a 5 y lo duro de la rutina de oficina.",
        "work=trabajar; job=empleo; boss=jefe; coffee=café; office=oficina; nine to five=de 9 a 5",
        "Rutinas laborales en presente simple: I get up, I go to work.",
        "¿Qué acciones de la mañana reconoces al inicio?"),
    "Every Breath You Take": (
        "The Police (1983): alguien observa cada movimiento de otra persona, una canción de amor obsesivo.",
        "breath=respiración; move=movimiento; watch=observar; every=cada; day=día; step=paso",
        "Every + sustantivo singular: every day, every move (cada día, cada movimiento).",
        "Anota todas las combinaciones con «every» que escuches."),
    "Does Your Mother Know": (
        "ABBA (1979): alguien le dice a una persona muy joven que coquetea que es demasiado joven.",
        "mother=madre; know=saber; young=joven; dance=bailar; play=jugar; out=afuera",
        "Preguntas con does (tercera persona): «Does your mother know…?»",
        "Escucha la pregunta del coro: ¿con qué palabra empieza?"),
    "Do You Believe in Magic": (
        "The Lovin' Spoonful (1965): sobre la magia de la música que hace bailar.",
        "believe=creer; magic=magia; music=música; dance=bailar; young=joven; feel=sentir",
        "Preguntas con do: «Do you believe…?» = ¿crees…?",
        "¿Qué responde el cantante a su propia pregunta?"),
    "Walking on Sunshine": (
        "Katrina and the Waves (1985): pura alegría porque la persona amada corresponde.",
        "walking=caminando; sunshine=sol, luz del sol; feel good=sentirse bien; sure=seguro/a; love=amor",
        "Presente continuo para lo que pasa ahora: «I'm walking» = estoy caminando.",
        "Escucha el coro: ¿qué exclamación sigue a «walking on sunshine»?"),
    "(Sittin' On) The Dock of the Bay": (
        "Otis Redding (1968): alguien mira el mar en un muelle y deja pasar el tiempo.",
        "sitting=sentado; dock=muelle; bay=bahía; ships=barcos; tide=marea; waste time=perder el tiempo",
        "Presente continuo: «sitting», «watching». Ojo: en inglés oral se pierde la g: sittin'.",
        "¿Qué mira el cantante mientras está sentado?"),
    "Seasons of Love": (
        "Del musical Rent (1996): ¿cómo se mide un año? Con números… o con amor.",
        "minutes=minutos; year=año; measure=medir; days=días; nights=noches; love=amor",
        "Números grandes: five hundred twenty-five thousand six hundred (525.600 minutos de un año).",
        "Escucha el número del comienzo y escríbelo en cifras."),
    "When I'm Sixty-Four": (
        "The Beatles (1967): un joven pregunta si su pareja lo seguirá queriendo cuando tenga 64 años.",
        "sixty-four=sesenta y cuatro; older=mayor; need=necesitar; feed=alimentar; hair=pelo; grandchildren=nietos",
        "Números y edad: «when I'm sixty-four» = cuando tenga 64 (en inglés se usa presente tras when).",
        "Anota los nombres de los nietos que se mencionan."),
    "Stronger (What Doesn't Kill You)": (
        "Kelly Clarkson (2011): una ruptura que te hace más fuerte.",
        "stronger=más fuerte; taller=más alto/a; alone=sola; lonely=solitaria; gone=ido; kill=matar",
        "Comparativos con -er: strong → stronger, tall → taller.",
        "Escucha el coro y anota los comparativos con -er."),
    "The Best": (
        "Tina Turner (1989): «eres simplemente el mejor», mejor que todos los demás.",
        "best=el mejor; better=mejor; anyone=cualquiera; heart=corazón; hold=sostener; simply=simplemente",
        "Superlativo: good → better → the best.",
        "¿Con qué palabra compara la cantante: «better than…»?"),
    "Count on Me": (
        "Bruno Mars (2010): una promesa de amistad: cuenta conmigo, como 1, 2, 3.",
        "count on=contar con; friend=amigo; sea=mar; lost=perdido; find=encontrar; need=necesitar",
        "Condicional real: «If you…, I'll…» = si tú…, yo…",
        "Escucha los números del coro y la promesa que hace el cantante."),
    "Lovely Day": (
        "Bill Withers (1977): un día puede ser horrible, pero con la persona amada se vuelve hermoso.",
        "lovely=precioso; day=día; morning=mañana; sun=sol; look at=mirar; know=saber",
        "Adjetivos con -ly que no son adverbios: lovely, friendly.",
        "Escucha la nota larga de «day»: ¿cuántos segundos la sostiene?"),
    # ------------------------------------------------------------------ B1
    "Unwritten": (
        "Natasha Bedingfield (2004): tu historia aún no está escrita; tú decides qué escribir.",
        "unwritten=sin escribir; page=página; begin=comenzar; pen=bolígrafo; words=palabras; open=abierto",
        "Prefijo un- para lo contrario: written → unwritten, known → unknown.",
        "¿Qué partes de un libro se mencionan (página, palabras…)?"),
    "Lean on Me": (
        "Bill Withers (1972): cuando estés débil, apóyate en mí; todos necesitamos a alguien.",
        "lean on=apoyarse en; strong=fuerte; help=ayudar; friend=amigo; carry on=seguir adelante; pain=dolor",
        "Presentarse como alguien que ayuda: «I'm a friend», «call me».",
        "Escucha el coro: ¿qué hay que hacer cuando no eres fuerte?"),
    "I Just Called to Say I Love You": (
        "Stevie Wonder (1984): no es una fecha especial; solo llamó para decir «te amo».",
        "call=llamar; say=decir; holiday=día festivo; spring=primavera; New Year's Day=Año Nuevo; mean=querer decir",
        "Pasado regular con -ed: called. Para expresar propósito: «called to say» = llamé para decir.",
        "Anota las fiestas o fechas que se mencionan."),
    "Help!": (
        "The Beatles (1965): alguien que antes no necesitaba a nadie ahora reconoce que necesita ayuda.",
        "help=ayuda; younger=más joven; needed=necesitaba; changed=cambió; feel=sentir; open up=abrirse",
        "Pasado regular con -ed: need → needed, change → changed. Y el comparativo young → younger.",
        "Anota los verbos en pasado terminados en -ed que escuches."),
    "Love Story": (
        "Taylor Swift (2008): una versión moderna de Romeo y Julieta con final feliz.",
        "young=joven; balcony=balcón; party=fiesta; father=padre; ring=anillo; princess=princesa",
        "Pasado irregular para contar una historia: met, saw, said, knew.",
        "Anota los verbos en pasado de la primera estrofa."),
    "Yellow": (
        "Coldplay (2000): las estrellas brillan para ti, y todo es amarillo.",
        "stars=estrellas; shine=brillar; yellow=amarillo; wrote=escribió; skin=piel; bones=huesos",
        "Pasado irregular: write → wrote, do → did.",
        "¿Qué brilla al principio de la canción? Escucha la primera frase."),
    "Oops!... I Did It Again": (
        "Britney Spears (2000): ella juega con los sentimientos de alguien… y lo vuelve a hacer.",
        "again=otra vez; play=jugar; lost=perdido; innocent=inocente; heart=corazón; think=pensar",
        "Pasado de do: did. Pregunta y negación: Did you…? / I didn't…",
        "Cuenta las veces que escuchas «did»."),
    "Did You Ever Have to Make Up Your Mind?": (
        "The Lovin' Spoonful (1966): elegir entre dos chicas es una decisión difícil.",
        "make up your mind=decidirse; pick=elegir; leave=dejar; easy=fácil; choose=escoger; mind=mente",
        "Pregunta en pasado con did: «Did you ever have to…?» = ¿alguna vez tuviste que…?",
        "Escucha la pregunta del título: ¿qué verbo va después de «did you ever»?"),
    "Somebody That I Used to Know": (
        "Gotye con Kimbra (2011): dos ex parejas recuerdan la relación, cada uno a su manera.",
        "used to=solía; know=conocer; happy=feliz; sad=triste; lonely=solo/a; over=terminado",
        "Hábitos pasados con used to: «somebody that I used to know» = alguien a quien conocía.",
        "¿Cuántas voces hay? ¿Qué cambia cuando entra la segunda?"),
    "While My Guitar Gently Weeps": (
        "George Harrison con The Beatles (1968): mira el mundo y su guitarra llora suavemente.",
        "guitar=guitarra; gently=suavemente; weep=llorar; floor=piso; sweep=barrer; love=amor",
        "Mientras pasaba algo: while + presente continuo / pasado continuo.",
        "Escucha la guitarra solista: ¿cuándo «llora» la guitarra?"),
    "I Still Haven't Found What I'm Looking For": (
        "U2 (1987): alguien ha buscado mucho y aún no encuentra lo que busca.",
        "climb=escalar; run=correr; found=encontrado; looking for=buscando; mountains=montañas; walls=murallas",
        "Present perfect con still: «I still haven't found» = todavía no he encontrado.",
        "Anota los verbos en present perfect: have climbed, have run…"),
    "Have You Ever Seen the Rain": (
        "Creedence Clearwater Revival (1970): una pregunta curiosa: ¿has visto la lluvia en un día de sol?",
        "rain=lluvia; sunny=soleado; calm=calma; storm=tormenta; ever=alguna vez; seen=visto",
        "Present perfect para experiencias: «Have you ever seen…?» = ¿has visto alguna vez…?",
        "Escucha la pregunta del coro y responde: Yes, I have / No, I haven't."),
    "Since U Been Gone": (
        "Kelly Clarkson (2004): desde que él se fue, ella por fin está bien.",
        "since=desde que; gone=ido; breathe=respirar; free=libre; get=obtener; finally=por fin",
        "Since + momento: since you left. En la canción «U been gone» es inglés oral (= you've been gone).",
        "Escucha el coro: ¿qué puede hacer ella ahora?"),
    "We've Only Just Begun": (
        "Carpenters (1970): una pareja recién casada que apenas comienza su vida juntos.",
        "begun=comenzado; only just=recién; white lace=encaje blanco; promises=promesas; together=juntos; grow=crecer",
        "Present perfect con just: «We've only just begun» = recién hemos empezado.",
        "¿Qué palabras de boda reconoces?"),
    "My Way": (
        "Frank Sinatra (1969): un hombre mayor mira atrás y dice que vivió a su manera.",
        "way=manera; regrets=arrepentimientos; planned=planeó; travelled=viajó; end=final; did it=lo hice",
        "Pasado simple para contar una vida: «I planned», «I travelled», «I did it».",
        "Anota los verbos en pasado de la primera estrofa."),
    "The Long and Winding Road": (
        "The Beatles (1970): el camino largo y sinuoso que lleva de vuelta a la persona amada.",
        "long=largo; winding=sinuoso; road=camino; door=puerta; lead=llevar; wind=viento",
        "Adjetivos en cadena: «the long and winding road» (el largo y sinuoso camino).",
        "¿A dónde lleva el camino? Escucha la primera estrofa."),
    # ------------------------------------------------------------------ B1: voz pasiva (D15–D21)
    "Born This Way": (
        "Lady Gaga (2011): un himno de aceptación: nací así y está bien.",
        "born=nacido; way=manera; mistakes=errores; love yourself=quiérete; perfect=perfecto; right=correcto",
        "Voz pasiva: «I was born» = nací (literalmente «fui nacido»).",
        "Escucha el coro: ¿cuántas veces oyes «born»?"),
    "Born to Run": (
        "Bruce Springsteen (1975): dos jóvenes quieren escapar de su ciudad, nacidos para correr.",
        "run=correr; town=pueblo; highway=carretera; tramps=vagabundos; escape=escapar; dream=sueño",
        "Pasiva con born + to: «born to run» = nacidos para correr.",
        "¿Qué quieren hacer los protagonistas con su pueblo?"),
    "Rome Wasn't Built in a Day": (
        "Morcheeba (2000): el amor, como Roma, no se construyó en un día; requiere tiempo.",
        "built=construido; day=día; time=tiempo; slowly=lentamente; wait=esperar; together=juntos",
        "Pasiva en pasado: «Rome wasn't built in a day» = Roma no se construyó en un día. Es también un refrán.",
        "Escucha el coro y fíjate en el verbo «wasn't built»."),
    "I Was Made for Lovin' You": (
        "KISS (1979): una canción de amor rock-disco: fui hecho para amarte.",
        "made=hecho; night=noche; feel=sentir; want=querer; need=necesitar; tonight=esta noche",
        "Pasiva en pasado: «I was made for…» = fui hecho para…",
        "Escucha el coro y cuenta cuántas veces se repite «I was made»."),
    "Torn": (
        "Natalie Imbruglia (1997): una relación que parecía perfecta y terminó; ella está destrozada.",
        "torn=roto, desgarrado; cold=frío; ashamed=avergonzada; naked=desnuda; told=dicho; floor=piso",
        "Participio irregular: tear → tore → torn. Pasiva: «I'm torn» = estoy destrozada.",
        "Escucha el coro y anota los adjetivos de sentimientos."),
    "Broken Wings": (
        "Mr. Mister (1985): aprender a volar con alas rotas, empezar de nuevo.",
        "broken=roto; wings=alas; fly=volar; learn=aprender; night=noche; free=libre",
        "Participio irregular: break → broke → broken. «Broken wings» = alas rotas.",
        "¿Qué tienen que aprender a hacer con las alas rotas?"),
    "It Must Have Been Love": (
        "Roxette (1987/1990): una mujer recuerda una relación que ya terminó y concluye que sí fue amor.",
        "must have been=debió de ser; over=terminado; pillow=almohada; wake up=despertar; wind=viento; touch=tocar",
        "Modal + have + participio para deducciones del pasado: «It must have been love».",
        "Escucha el coro: ¿qué dice después de «it must have been love»?"),
    "Should I Stay or Should I Go": (
        "The Clash (1982): la gran duda: ¿me quedo o me voy?",
        "stay=quedarse; go=irse; trouble=problemas; double=doble; know=saber; let me=déjame",
        "Modal should en preguntas: «Should I stay?» = ¿debería quedarme?",
        "Escucha el coro y anota qué pasará si se queda y si se va."),
    "Hallelujah": (
        "Canción de Leonard Cohen; esta es la versión de Jeff Buckley (1994), una de las más famosas.",
        "chord=acorde; played=tocado; secret=secreto; broken=roto; cold=frío; Lord=Señor",
        "Present perfect: «I've heard», «I've seen». Fíjate en la forma has/have + participio.",
        "Cuenta cuántas veces se canta «Hallelujah» al final."),
    "I've Just Seen a Face": (
        "The Beatles (1965): acaba de ver un rostro que no puede olvidar.",
        "just=recién; seen=visto; face=cara; forget=olvidar; met=conocí; place=lugar",
        "Present perfect con just: «I've just seen» = acabo de ver.",
        "Escucha el comienzo: ¿qué acaba de ver el cantante?"),
    "We Will Rock You": (
        "Queen (1977): el ritmo de dos golpes y una palmada que se canta en los estadios.",
        "rock=sacudir, hacer vibrar; boy=chico; noise=ruido; street=calle; face=cara; mud=barro",
        "Futuro con will: «We will rock you». Pasiva en la vida real: «the song is sung in stadiums».",
        "Marca el ritmo con las manos: pie, pie, palmada."),
    "Under Pressure": (
        "Queen con David Bowie (1981): la presión de la vida moderna y la importancia del amor.",
        "pressure=presión; people=gente; streets=calles; love=amor; chance=oportunidad; burns=quema",
        "Pasiva en present perfect para causas y efectos: «people have been…». Escucha los verbos en -ing.",
        "¿Con qué sonido característico empieza la canción?"),
    "Viva la Vida": (
        "Coldplay (2008): un rey que antes gobernaba el mundo y ahora lo perdió todo.",
        "rule=gobernar; king=rey; seas=mares; sweep=barrer; streets=calles; owned=poseía",
        "Pasado habitual: «The king used to rule…» = el rey antes gobernaba…",
        "Anota los verbos en pasado de la primera estrofa."),
    "Fix You": (
        "Coldplay (2005): cuando todo sale mal, alguien promete intentar ayudarte a sanar.",
        "fix=arreglar; try=intentar; tired=cansado/a; tears=lágrimas; lights=luces; home=casa",
        "Pasiva en el sentido de «ser ayudado»: you will be guided = serás guiado/a.",
        "Escucha el coro: ¿qué guiarán las luces?"),
    # ------------------------------------------------------------------ B2
    "I Will Always Love You": (
        "Canción de Dolly Parton; esta es la versión de Whitney Houston (1992) para la película «El guardaespaldas».",
        "always=siempre; leave=irse; memories=recuerdos; joy=alegría; wish=desear; hope=esperar",
        "Futuro con will para promesas: «I will always…» = siempre…",
        "Escucha el comienzo a capela: ¿cuánto tarda en entrar la música?"),
    "Que Sera, Sera (Whatever Will Be, Will Be)": (
        "Doris Day (1956): una niña pregunta qué será en el futuro; la respuesta es «lo que será, será».",
        "future=futuro; pretty=bonita; rich=rica; mother=madre; teacher=profesor/a; whatever=lo que sea",
        "Predicciones con will: «Will I be happy?» = ¿seré feliz?",
        "Anota las preguntas que hace la niña a su madre."),
    "Could You Be Loved": (
        "Bob Marley & The Wailers (1980): ¿podrías ser amado y ser amado de verdad?",
        "loved=amado; could=podría; road=camino; fool=engañar; life=vida; love=amor",
        "Modal could para posibilidad: «Could you be loved?» = ¿podrías ser amado?",
        "Escucha el coro y anota cuántas veces aparece «could»."),
    "Maybe I'm Amazed": (
        "Paul McCartney (1970): quizá estoy asombrado de cómo me amas.",
        "maybe=quizás; amazed=asombrado; afraid=asustado; lonely=solo; help=ayudar; understand=entender",
        "Cautela con maybe: «Maybe I'm…» = quizás yo…",
        "Escucha el título: ¿qué emoción sigue a «maybe»?"),
    "Losing My Religion": (
        "R.E.M. (1991): la expresión del título es del sur de EE. UU. y significa perder la paciencia.",
        "losing=perdiendo; corner=rincón; spotlight=foco; said=dicho; think=pensar; thought=pensé",
        "Verbos prudentes: think, seem, guess. «I think I saw it» = creo que lo vi (sin estar seguro).",
        "Anota los verbos de pensamiento: think, thought, saw."),
    "Bohemian Rhapsody": (
        "Queen (1975): una mini ópera rock en varias partes, de la balada al hard rock.",
        "real life=vida real; fantasy=fantasía; mama=mamá; killed=mató; escape=escapar; matter=importar",
        "Preguntas de cautela: «Is this real?», «Could this be…?». Útiles para dudar de un resultado.",
        "Cuenta cuántas partes distintas tiene la canción (balada, ópera, rock…)."),
    "Ain't No Mountain High Enough": (
        "Marvin Gaye y Tammi Terrell (1967): ninguna montaña, valle o río impedirá llegar a ti.",
        "mountain=montaña; valley=valle; river=río; high=alto; low=bajo; wide=ancho",
        "Adjetivo + enough: high enough = lo bastante alto. «Ain't» = isn't (inglés oral).",
        "Anota los tres accidentes geográficos y su adjetivo."),
    "Higher Love": (
        "Steve Winwood (1986): la búsqueda de un amor más alto.",
        "higher=más alto; love=amor; night=noche; world=mundo; bring=traer; somewhere=en algún lugar",
        "Comparativos: high → higher. Tendencias: «go higher» = subir.",
        "Escucha el coro: ¿qué pide traer el cantante?"),
    "All You Need Is Love": (
        "The Beatles (1967): todo lo que necesitas es amor; se transmitió en vivo al mundo entero.",
        "need=necesitar; love=amor; easy=fácil; learn=aprender; nothing=nada; nowhere=ninguna parte",
        "Incontables: love, music, information. No llevan «a» ni plural.",
        "Escucha el coro: ¿cuántas veces oyes «love»?"),
    "Can't Buy Me Love": (
        "The Beatles (1964): el dinero no puede comprar el amor.",
        "buy=comprar; money=dinero; diamond ring=anillo de diamantes; care=importar; feel=sentir; give=dar",
        "Incontables: money, love. Se dice «much money», no «many moneys».",
        "Escucha la primera estrofa: ¿qué objeto caro se menciona?"),
    "The Sound of Silence": (
        "Simon & Garfunkel (1964): un sueño en el que la gente habla sin hablar y escucha sin oír.",
        "silence=silencio; darkness=oscuridad; vision=visión; people=gente; talking=hablando; hearing=oyendo",
        "Artículos: «the sound of silence» (the + sustantivo concreto; silence sin artículo, en general).",
        "Escucha la primera línea: ¿a quién saluda el cantante?"),
    "A Hard Day's Night": (
        "The Beatles (1964): después de un día de trabajo duro, llegar a casa lo compensa todo.",
        "hard=duro; day=día; night=noche; work=trabajar; sleep=dormir; home=casa",
        "El genitivo sajón: «a hard day's night» = la noche de un día duro.",
        "Escucha el acorde inicial: es uno de los más famosos del rock."),
    "The Scientist": (
        "Coldplay (2002): un científico arrepentido quiere volver al principio.",
        "science=ciencia; numbers=números; questions=preguntas; puzzles=rompecabezas; start=comienzo; apart=separados",
        "Artículos con sustantivos generales: science, numbers (sin «the»). The scientist (uno concreto).",
        "Anota las palabras de ciencia que escuches."),
    "Hey Jude": (
        "Paul McCartney con The Beatles (1968): consejos a un amigo para que se anime; termina con un coro larguísimo.",
        "afraid=asustado; better=mejor; begin=comenzar; carry=cargar; world=mundo; shoulders=hombros",
        "Aconsejar con prudencia, como al presentar resultados: «You could…», «You might…», «Don't be afraid to…».",
        "Escucha el final: ¿cuántos minutos dura el coro de «na, na, na»?"),
    "She Blinded Me with Science": (
        "Thomas Dolby (1982): una parodia sobre un científico deslumbrado por una colega.",
        "science=ciencia; blinded=cegó; technology=tecnología; laboratory=laboratorio; lesson=lección; Doctor=doctor",
        "Pasado regular: blind → blinded. Vocabulario de laboratorio.",
        "¿Qué palabra se grita varias veces en la canción?"),
    "Space Oddity": (
        "David Bowie (1969): el astronauta Major Tom se despide de la Tierra desde el espacio.",
        "ground control=control de tierra; countdown=cuenta regresiva; engines=motores; spaceship=nave; floating=flotando; Earth=Tierra",
        "Resultados y datos: la cuenta regresiva (ten, nine…) y el lenguaje técnico de la misión.",
        "Escucha la cuenta regresiva: ¿desde qué número empieza?"),
    "You're the One That I Want": (
        "John Travolta y Olivia Newton-John (1978), del musical Grease.",
        "one=el/la indicado/a; want=querer; chills=escalofríos; control=control; power=poder; need=necesitar",
        "Oración relativa: «the one that I want» = la persona que quiero.",
        "Escucha el título: ¿qué pronombre relativo usa (that, who, which)?"),
    "The Man Who Sold the World": (
        "David Bowie (1970): un encuentro misterioso con «el hombre que vendió el mundo».",
        "man=hombre; sold=vendió; world=mundo; stairs=escaleras; met=conocí; face=cara",
        "Oración relativa con who para personas: «the man who sold the world».",
        "Escucha el título y fíjate en «who»."),
    "Ironic": (
        "Alanis Morissette (1995): una lista de pequeñas desgracias de la vida, ¿irónicas o no?",
        "ironic=irónico; rain=lluvia; wedding day=día de la boda; advice=consejo; traffic jam=atasco; late=tarde",
        "Contraste: but, however, although. ¿Son irónicas de verdad las situaciones de la canción?",
        "Anota tres situaciones de mala suerte que se mencionan."),
    "Bitter Sweet Symphony": (
        "The Verve (1997): la vida es una sinfonía agridulce.",
        "bitter=amargo; sweet=dulce; symphony=sinfonía; money=dinero; change=cambiar; mould=molde",
        "Contraste de opuestos en una palabra: bittersweet (agridulce).",
        "Escucha la melodía de cuerdas del comienzo."),
    "Because of You": (
        "Kelly Clarkson (2004): por culpa de los errores de otros, ella aprendió a protegerse.",
        "because of=por culpa de; mistakes=errores; hurt=herir; afraid=asustada; learned=aprendí; play safe=ir a lo seguro",
        "Causa: because of + sustantivo / because + oración.",
        "Anota las consecuencias que siguen a «because of you»."),
    "Rolling in the Deep": (
        "Adele (2010): después de una traición, la cantante canta con rabia lo que pudieron haber tenido.",
        "fire=fuego; heart=corazón; deep=profundo; scars=cicatrices; treasure=tesoro; had it all=lo tuvimos todo",
        "Causa y efecto: «because of that…», «as a result…». Y could have + participio: lo que pudo pasar y no pasó.",
        "Escucha el coro: ¿qué podrían haber tenido?"),
    "If You Leave Me Now": (
        "Chicago (1976): si me dejas ahora, te llevarás lo mejor de mí.",
        "leave=dejar; take away=llevarse; part=parte; love=amor; please=por favor; stay=quedarse",
        "Condicional real: «If you leave me now, you'll take…»",
        "Escucha la primera línea: identifica el «if» y el resultado."),
    "If You Love Somebody Set Them Free": (
        "Sting (1985): si amas a alguien, déjalo libre.",
        "love=amar; set free=liberar; somebody=alguien; keep=retener; prison=prisión; sun=sol",
        "Condicional real con imperativo: «If you love somebody, set them free».",
        "Escucha el título: ¿cuál es la condición y cuál el consejo?"),
    "If I Had $1000000": (
        "Barenaked Ladies (1992): qué compraría si tuviera un millón de dólares (cosas muy graciosas).",
        "house=casa; car=auto; fur coat=abrigo de piel; buy=comprar; million=millón; monkey=mono",
        "Segundo condicional: «If I had…, I would buy…» (si tuviera…, compraría…).",
        "Anota tres cosas que compraría el cantante."),
    "If I Were a Boy": (
        "Beyoncé (2008): si yo fuera chico, entendería mejor lo que siente una mujer.",
        "boy=chico; roll out of bed=levantarse; wear=usar ropa; friends=amigos; listen=escuchar; understand=entender",
        "Segundo condicional formal: «If I were…» (no «was») = si yo fuera…",
        "Escucha el título y fíjate en «were»."),
    "Penny Lane": (
        "The Beatles (1967): una calle de Liverpool vista a través de sus personajes: el barbero, el banquero, el bombero.",
        "barber=barbero; banker=banquero; fireman=bombero; nurse=enfermera; street=calle; shelter=refugio",
        "Grupos nominales: «fire engine» (camión de bomberos), «bus shelter» (paradero), «street name».",
        "Anota las profesiones que se mencionan."),
    "Big Yellow Taxi": (
        "Joni Mitchell (1970): una crítica al desarrollo: pavimentaron el paraíso para hacer un estacionamiento.",
        "paradise=paraíso; parking lot=estacionamiento; trees=árboles; museum=museo; DDT=DDT (pesticida); taxi=taxi",
        "Grupos nominales: «parking lot», «big yellow taxi» (adjetivos y sustantivos en cadena).",
        "Anota los grupos de dos o tres palabras que escuches."),
    "Imagine": (
        "John Lennon (1971): imagina un mundo sin fronteras ni conflictos.",
        "imagine=imaginar; heaven=cielo; countries=países; people=gente; peace=paz; dreamer=soñador",
        "Imperativo + -ing para escribir una discusión: «Imagine people living in…» (imagina a personas viviendo en…).",
        "Anota las cosas que el cantante pide imaginar sin."),
    "Man in the Mirror": (
        "Michael Jackson (1988): para cambiar el mundo, empieza por el hombre en el espejo.",
        "mirror=espejo; change=cambiar; start=empezar; ways=costumbres; message=mensaje; better place=mejor lugar",
        "Resumir y concluir: «If we want better results, we need to change…».",
        "Escucha el coro: ¿por quién hay que empezar?"),
    "Don't Stop Believin'": (
        "Journey (1981): una chica de pueblo y un chico de ciudad toman un tren hacia cualquier parte.",
        "small town=pueblo; city boy=chico de ciudad; train=tren; anywhere=a cualquier parte; believe=creer; feeling=sentimiento",
        "Imperativo negativo: «Don't stop…» = no dejes de…",
        "Escucha la primera estrofa y anota quién toma el tren."),
    "Let's Get It Started": (
        "The Black Eyed Peas (2004): una invitación a empezar la fiesta.",
        "start=empezar; let's=vamos a; party=fiesta; get=hacer que; ready=listo; now=ahora",
        "Frases de señalización: «Let's get started», «Let's begin» para abrir una presentación.",
        "¿Qué frase se repite en el coro?"),
    "The Climb": (
        "Miley Cyrus (2009): lo importante no es llegar arriba, sino el camino.",
        "climb=subida, escalada; mountain=montaña; battle=batalla; uphill=cuesta arriba; keep moving=seguir avanzando; faith=fe",
        "Señalización: «What really matters is…» (lo que realmente importa es…).",
        "Escucha el coro: ¿qué es lo que realmente importa?"),
    "Up Where We Belong": (
        "Joe Cocker y Jennifer Warnes (1982), de la película «Oficial y caballero».",
        "belong=pertenecer; mountain=montaña; eagles=águilas; road=camino; up=arriba; love=amor",
        "Explicar gráficos: «up», «higher», «at the top» (arriba, más alto, en la cima).",
        "Escucha el coro: ¿qué animales vuelan?"),
    "Tell Me Why": (
        "The Beatles (1964): el cantante pide una explicación: dime por qué.",
        "tell=decir; why=por qué; cry=llorar; lie=mentir; sorry=perdón; wrong=equivocado",
        "Responder y pedir aclaraciones: «Tell me why…», «Could you explain why…?»",
        "Escucha el coro y anota qué quiere saber el cantante."),
    "Why Does It Always Rain on Me?": (
        "Travis (1999): ¿por qué siempre llueve sobre mí? Una pregunta con humor melancólico.",
        "rain=lluvia; always=siempre; lie=mentir; seventeen=diecisiete; sunshine=sol; thunder=trueno",
        "Preguntas con why + does: «Why does it always rain on me?»",
        "Escucha el coro y fíjate en el orden: Why + does + it + always + rain."),
    "Somebody Told Me": (
        "The Killers (2004): alguien le contó un rumor a otra persona en una discoteca.",
        "somebody=alguien; told=dijo; heard=oyó; rumour=rumor; boyfriend=novio; girlfriend=novia",
        "Citar a otros: «Somebody told me that…», «I heard that…» (reported speech).",
        "Escucha el coro y anota qué le dijeron al cantante."),
    "I Heard It Through the Grapevine": (
        "Marvin Gaye (1968): se enteró por rumores de que su pareja lo iba a dejar.",
        "heard=oí; grapevine=rumores (literal: vid); surprise=sorpresa; lose=perder; mind=mente; told=dicho",
        "Citar fuentes: «I heard it through the grapevine» = me enteré por rumores (no es una fuente confiable).",
        "Escucha el coro: ¿cómo se enteró el cantante?"),
    "We Are the Champions": (
        "Queen (1977): el himno de los campeones, que se canta en los estadios.",
        "champions=campeones; mistakes=errores; sentence=condena; bed of roses=lecho de rosas; fight=luchar; end=final",
        "Presentar un logro: «We are the champions». Conclusión de un proceso largo.",
        "Escucha el coro: ¿hasta cuándo seguirán luchando?"),
    "Hall of Fame": (
        "The Script con will.i.am (2012): puedes ser lo que quieras y llegar al salón de la fama.",
        "fame=fama; hall=salón; teacher=profesor; preacher=predicador; believe=creer; world=mundo",
        "Presentación final: modal can para lo posible: «You can be…».",
        "Anota las profesiones que se mencionan en el coro."),
}
