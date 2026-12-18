"""Builds one concept site per lead into docs/<slug>/index.html.

Every page carries a fixed banner and noindex: these are unsolicited previews,
not the businesses' official sites. Only facts taken from their public Google
listing are used (name, category, town, address, phone, rating, review count).
Service lists are generic for the trade and marked as placeholder copy.
"""
import json, re, html, hashlib, os, sys, unicodedata
from urllib.parse import quote_plus

E = html.escape
OWNER = "Md Jahirul Islam"
EMAIL = "muhmd.jahir@gmail.com"

# ---------------------------------------------------------------- copy
T = {
 "en": dict(concept="Concept preview for {name}, designed by "+OWNER+". Not the official website.", contact="Contact the designer",
   call="Call now", quote="Get a free quote", reviews="Google reviews", rating="rating", local="Local to {town}",
   services="What we do", serv_sub="Placeholder service list for this concept. The real site would use your own.",
   how="How it works", steps=[("Call or message","Tell us what you need. We'll ask a few questions and book a time."),("Clear price","You get a straightforward quote before any work starts."),("Job done right","We do the work, tidy up, and make sure you're happy.")],
   proof="Trusted by your neighbours", proof_sub="{rating} out of 5 from {count} reviews on Google.", read="Read the reviews on Google",
   area="Serving {town} and nearby", visit="Find us", ready="Ready when you are", ready_sub="One call is all it takes.",
   footer="This page is an unofficial design concept. Content marked as placeholder would be replaced with your own.", menu=["Services","How it works","Reviews","Contact"]),
 "de": dict(concept="Designentwurf für {name}, gestaltet von "+OWNER+". Nicht die offizielle Website.", contact="Gestalter kontaktieren",
   call="Jetzt anrufen", quote="Kostenloses Angebot", reviews="Google-Bewertungen", rating="Bewertung", local="Vor Ort in {town}",
   services="Unsere Leistungen", serv_sub="Beispielhafte Leistungen für diesen Entwurf. Die echte Seite zeigt Ihre eigenen.",
   how="So einfach geht's", steps=[("Anrufen oder schreiben","Sie sagen uns, was Sie brauchen, und wir vereinbaren einen Termin."),("Klarer Preis","Sie erhalten ein faires Angebot, bevor die Arbeit beginnt."),("Sauber erledigt","Wir erledigen den Auftrag und hinterlassen alles ordentlich.")],
   proof="Von Kunden aus der Region empfohlen", proof_sub="{rating} von 5 Sternen bei {count} Google-Bewertungen.", read="Bewertungen auf Google lesen",
   area="Für {town} und Umgebung", visit="So finden Sie uns", ready="Wir sind für Sie da", ready_sub="Ein Anruf genügt.",
   footer="Diese Seite ist ein inoffizieller Designentwurf. Als Beispiel markierte Inhalte würden durch Ihre eigenen ersetzt.", menu=["Leistungen","Ablauf","Bewertungen","Kontakt"]),
 "fr": dict(concept="Maquette pour {name}, conçue par "+OWNER+". Ce n'est pas le site officiel.", contact="Contacter le designer",
   call="Appeler", quote="Devis gratuit", reviews="avis Google", rating="note", local="À {town} et alentours",
   services="Nos prestations", serv_sub="Liste indicative pour cette maquette. Le vrai site présenterait vos propres prestations.",
   how="Comment ça marche", steps=[("Appelez-nous","Dites-nous ce dont vous avez besoin, on fixe un rendez-vous."),("Prix clair","Vous recevez un devis simple avant le début des travaux."),("Travail soigné","On réalise l'intervention et on laisse tout propre.")],
   proof="Recommandé près de chez vous", proof_sub="{rating} sur 5 d'après {count} avis Google.", read="Lire les avis sur Google",
   area="{town} et environs", visit="Nous trouver", ready="On est là pour vous", ready_sub="Un simple appel suffit.",
   footer="Cette page est une maquette non officielle. Les contenus indicatifs seraient remplacés par les vôtres.", menu=["Prestations","Étapes","Avis","Contact"]),
 "it": dict(concept="Bozza grafica per {name}, realizzata da "+OWNER+". Non è il sito ufficiale.", contact="Contatta il designer",
   call="Chiama ora", quote="Preventivo gratuito", reviews="recensioni Google", rating="valutazione", local="A {town} e dintorni",
   services="Cosa facciamo", serv_sub="Elenco indicativo per questa bozza. Il sito vero mostrerebbe i vostri servizi.",
   how="Come funziona", steps=[("Chiamaci","Dicci di cosa hai bisogno e fissiamo un appuntamento."),("Prezzo chiaro","Ricevi un preventivo semplice prima di iniziare."),("Lavoro fatto bene","Eseguiamo il lavoro e lasciamo tutto in ordine.")],
   proof="Scelto da chi abita vicino a te", proof_sub="{rating} su 5 da {count} recensioni Google.", read="Leggi le recensioni su Google",
   area="{town} e dintorni", visit="Dove siamo", ready="Siamo pronti", ready_sub="Basta una telefonata.",
   footer="Questa pagina è una bozza non ufficiale. I contenuti indicativi verrebbero sostituiti con i vostri.", menu=["Servizi","Come funziona","Recensioni","Contatti"]),
}

HERO = {  # (headline, sub) per theme and language
 "trade": {"en":("Fast, honest {trade} in {town}.","Straight answers, fair prices and work that lasts."),
           "de":("Ihr {trade} in {town}.","Schnell vor Ort, faire Preise, saubere Arbeit."),
           "fr":("Votre {trade} à {town}.","Rapide, honnête et soigné."),
           "it":("Il tuo {trade} a {town}.","Veloce, onesto, fatto bene.")},
 "clean": {"en":("A cleaner home in {town}, without lifting a finger.","Reliable, careful cleaning you can book in one call."),
           "de":("Sauberkeit in {town}, ganz ohne Stress.","Zuverlässige Reinigung, mit einem Anruf gebucht."),
           "fr":("Un intérieur impeccable à {town}.","Un nettoyage fiable et soigné, réservé en un appel."),
           "it":("Pulizia impeccabile a {town}.","Affidabile e accurata, prenoti con una telefonata.")},
 "garden":{"en":("Outdoor spaces in {town}, done beautifully.","Lawns, beds and borders cared for by people who love the work."),
           "de":("Schöne Gärten in {town}.","Pflege und Gestaltung mit Liebe zum Detail."),
           "fr":("De beaux extérieurs à {town}.","Création et entretien, avec soin."),
           "it":("Giardini curati a {town}.","Progettazione e manutenzione, con passione.")},
 "auto":  {"en":("Honest car repair in {town}.","Clear diagnosis, fair quotes, and your car back on the road."),
           "de":("Ihre Werkstatt in {town}.","Ehrliche Diagnose, faire Preise, schnell wieder mobil."),
           "fr":("Votre garage à {town}.","Diagnostic clair, prix justes, vite reparti."),
           "it":("La tua officina a {town}.","Diagnosi chiara, prezzi giusti, subito in strada.")},
}

SERV = {
 "plumb": {"en":["Leaks & burst pipes","Boilers & water heaters","Drains & blockages","Bathroom & kitchen fitting","Emergency call-outs","Pipework & repairs"],
           "de":["Rohrbruch & Lecks","Heizung & Warmwasser","Abfluss & Verstopfung","Bad & Küche","Notdienst","Installation & Reparatur"],
           "fr":["Fuites & dégâts des eaux","Chauffe-eau & chaudière","Débouchage","Salle de bain & cuisine","Dépannage urgent","Installation & réparation"],
           "it":["Perdite & rotture","Caldaie & scaldabagni","Scarichi & otturazioni","Bagni & cucine","Pronto intervento","Impianti & riparazioni"]},
 "elec":  {"en":["Rewiring","Fuse boxes & panels","Lighting & sockets","EV chargers","Fault finding","Safety inspections"],
           "de":["Neuverkabelung","Sicherungskasten","Licht & Steckdosen","Wallbox","Fehlersuche","Sicherheitsprüfung"],
           "fr":["Mise aux normes","Tableau électrique","Éclairage & prises","Borne de recharge","Recherche de panne","Diagnostic"],
           "it":["Rifacimento impianti","Quadri elettrici","Luci & prese","Wallbox","Ricerca guasti","Verifiche di sicurezza"]},
 "hvac":  {"en":["AC installation","Furnace repair","Heat pumps","Seasonal tune-ups","Ductwork","24/7 emergency"]},
 "roof":  {"en":["Roof repairs","Full replacements","Storm damage","Gutters","Flat roofs","Free inspections"]},
 "handy": {"en":["Small repairs","Furniture assembly","Doors & windows","Drywall & patching","Fixtures & fittings","Odd jobs"]},
 "paint": {"en":["Interior painting","Exterior painting","Wallpapering","Cabinet refinishing","Decks & fences","Colour advice"],
           "de":["Innenanstrich","Fassade","Tapezieren","Lackierarbeiten","Holzschutz","Farbberatung"]},
 "clean": {"en":["Regular home cleaning","Deep cleans","Move-in / move-out","Office cleaning","Windows","Carpets & upholstery"],
           "de":["Unterhaltsreinigung","Grundreinigung","Büroreinigung","Fensterreinigung","Treppenhaus","Bauendreinigung"],
           "fr":["Ménage régulier","Grand nettoyage","Fin de bail","Bureaux","Vitres","Moquettes"],
           "it":["Pulizie domestiche","Pulizie a fondo","Fine locazione","Uffici","Vetri","Condomini"]},
 "garden":{"en":["Lawn care & mowing","Planting & borders","Hedges & trimming","Patios & paving","Garden clearance","Seasonal clean-ups"],
           "de":["Rasenpflege","Bepflanzung","Heckenschnitt","Pflasterarbeiten","Gartenräumung","Saisonpflege"],
           "fr":["Tonte & entretien","Plantations","Taille de haies","Terrasses & dallage","Débroussaillage","Entretien saisonnier"],
           "it":["Cura del prato","Piantumazioni","Potatura siepi","Pavimentazioni","Sgombero giardini","Manutenzione stagionale"]},
 "auto":  {"en":["Servicing","Brakes","Diagnostics","Tyres & alignment","MOT prep & inspections","Engine & transmission"],
           "de":["Inspektion","Bremsen","Diagnose","Reifen & Achsvermessung","HU/AU-Vorbereitung","Motor & Getriebe"],
           "fr":["Entretien & vidange","Freinage","Diagnostic","Pneus & géométrie","Préparation contrôle technique","Moteur & boîte"],
           "it":["Tagliandi","Freni","Diagnosi","Gomme & convergenza","Revisione","Motore & cambio"]},
}
TRADE_WORD = {
 "plumb":{"en":"plumbing","de":"Installateur","fr":"plombier","it":"idraulico"},
 "elec":{"en":"electrical work","de":"Elektriker","fr":"électricien","it":"elettricista"},
 "hvac":{"en":"heating & cooling"},"roof":{"en":"roofing"},"handy":{"en":"handyman help"},
 "paint":{"en":"painting","de":"Malerbetrieb"},
}

def kind_of(q, cat):
    s = (q + " " + cat).lower()
    for k, ws in [("clean",["clean","reinigung","nettoyage","pulizie","maid","janitor","window"]),("garden",["landscap","lawn","garden","paysag","giardin","garten"]),
                  ("auto",["auto","car ","garage","werkstatt","officina","mechanic","tire","tyre","body shop"]),("plumb",["plumb","sanitär","plomb","idraul"]),
                  ("elec",["electric","elektr","électr","elettric"]),("hvac",["hvac","heating","air cond"]),("roof",["roof"]),("paint",["paint","decorat","maler"]),("handy",["handyman"])]:
        if any(w in s for w in ws): return k
    return "handy"

THEME = {"clean":"clean","garden":"garden","auto":"auto"}

ICONS = {  # simple line icons, 24x24
 "phone":'<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
 "star":'<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
 "pin":'<path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
 "check":'<path d="m5 12 4 4 10-10"/>',
 "arrow":'<path d="M5 12h14M13 6l6 6-6 6"/>',
}
SVC_ICON = ['<path d="M14 7l3-3 3 3-3 3M4 20l9-9"/><path d="M7 14l3 3"/>','<path d="M12 3v4M12 17v4M3 12h4M17 12h4"/><circle cx="12" cy="12" r="4"/>',
            '<path d="M4 20h16M6 20V9l6-5 6 5v11"/><path d="M10 20v-5h4v5"/>','<path d="M4 7h16M4 12h10M4 17h7"/>',
            '<path d="M13 3 5 14h6l-1 7 8-11h-6z"/>','<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>']
def ic(name_or_path, size=22):
    p = ICONS.get(name_or_path, name_or_path)
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>'

# ---------------------------------------------------------------- themes
PAL = {
 "trade":[("#0E1726","#FF6A1A","#F4F1EA"),("#10192B","#F5B700","#F3F2EE"),("#0B1D2A","#2FB4FF","#EEF3F6"),("#151515","#E84A27","#F2EFE9")],
 "clean":[("#0F3B3A","#3FC1A5","#F3FBF8"),("#1D2B4F","#7AA8FF","#F4F7FF"),("#2E2340","#C79BFF","#FAF6FF"),("#123247","#5DD3E0","#F1FAFB")],
 "garden":[("#17301F","#C8D96F","#F4F0E4"),("#1E2B1A","#E3A857","#F5EFE2"),("#0F2A24","#9ED9A0","#EFF4EC"),("#26301C","#E8C547","#F6F2E3")],
 "auto":[("#121417","#E10600","#ECEDEF"),("#14171C","#FFC21A","#EEEFF1"),("#101418","#00B2FF","#ECF0F3"),("#171717","#FF5A1F","#EFEDEA")],
}
FONTS = {
 "trade":("Archivo:wght@500;700;900","Archivo","Inter:wght@400;500;600","Inter"),
 "clean":("Fraunces:opsz,wght@9..144,500;9..144,700","Fraunces","Inter:wght@400;500;600","Inter"),
 "garden":("DM+Serif+Display","DM Serif Display","DM+Sans:wght@400;500;700","DM Sans"),
 "auto":("Barlow+Condensed:wght@600;800","Barlow Condensed","Barlow:wght@400;500;600","Barlow"),
}

def hero_art(theme, ac, ink):
    if theme == "trade":
        grid = "".join(f'<path d="M{x} 0V420" />' for x in range(0, 520, 40)) + "".join(f'<path d="M0 {y}H520" />' for y in range(0, 440, 40))
        return f'''<svg viewBox="0 0 520 420" class="art" aria-hidden="true"><g stroke="#ffffff14" stroke-width="1">{grid}</g>
<g fill="none" stroke="{ac}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"><path class="draw" d="M40 330H180V190H330V90H480"/></g>
<g fill="none" stroke="#fff" stroke-width="4" opacity=".9"><circle cx="180" cy="190" r="18"/><circle cx="330" cy="90" r="18"/><rect x="420" y="300" width="70" height="70" rx="12"/></g>
<g fill="{ac}"><circle cx="40" cy="330" r="9"/><circle cx="480" cy="90" r="9"/></g>
<text x="440" y="345" fill="#fff" font-size="26" font-weight="900" font-family="Archivo">✓</text></svg>'''
    if theme == "clean":
        b = "".join(f'<circle class="bub b{i%3}" cx="{cx}" cy="{cy}" r="{r}" fill="url(#g)" stroke="#fff" stroke-opacity=".7"/>' for i,(cx,cy,r) in enumerate([(150,250,110),(320,150,70),(390,300,46),(260,350,28),(90,110,34),(440,170,20)]))
        return f'''<svg viewBox="0 0 520 420" class="art" aria-hidden="true"><defs><radialGradient id="g" cx=".35" cy=".3"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".6" stop-color="{ac}" stop-opacity=".25"/><stop offset="1" stop-color="{ac}" stop-opacity=".45"/></radialGradient></defs>{b}
<path d="M430 70l8 22 22 8-22 8-8 22-8-22-22-8 22-8z" fill="{ac}"/><path d="M70 330l5 14 14 5-14 5-5 14-5-14-14-5 14-5z" fill="{ac}"/></svg>'''
    if theme == "garden":
        leaf = lambda x,y,r,s,c: f'<path transform="translate({x} {y}) rotate({r}) scale({s})" d="M0 0C60-70 160-70 220 0 160 70 60 70 0 0z" fill="{c}"/><path transform="translate({x} {y}) rotate({r}) scale({s})" d="M0 0H210" stroke="{ink}" stroke-opacity=".35" stroke-width="3"/>'
        return f'''<svg viewBox="0 0 520 420" class="art" aria-hidden="true">{leaf(60,330,-55,1.3,ac)}{leaf(200,360,-80,1.0,"#ffffff22")}{leaf(260,330,-20,1.2,ac+"bb")}{leaf(120,200,-35,.8,"#ffffff30")}
<circle cx="410" cy="110" r="56" fill="{ac}" opacity=".9"/></svg>'''
    # auto
    ticks = "".join(f'<path transform="rotate({a} 260 260)" d="M260 70v{26 if a%30==0 else 12}" stroke="#fff" stroke-opacity="{.9 if a%30==0 else .4}" stroke-width="4"/>' for a in range(-120, 121, 10))
    return f'''<svg viewBox="0 0 520 420" class="art" aria-hidden="true"><path d="M90 330A190 190 0 1 1 430 330" fill="none" stroke="#ffffff1a" stroke-width="28" stroke-linecap="round"/>
<path class="gauge" d="M90 330A190 190 0 1 1 430 330" fill="none" stroke="{ac}" stroke-width="28" stroke-linecap="round" pathLength="100" stroke-dasharray="72 100"/>{ticks}
<g class="needle"><path d="M260 260L380 150" stroke="#fff" stroke-width="8" stroke-linecap="round"/></g><circle cx="260" cy="260" r="22" fill="#fff"/><circle cx="260" cy="260" r="9" fill="{ac}"/></svg>'''

CSS = """
*{box-sizing:border-box;margin:0}html{scroll-behavior:smooth}body{font-family:var(--bf),system-ui,sans-serif;color:var(--ink);background:var(--paper);-webkit-font-smoothing:antialiased;line-height:1.55}
a{color:inherit;text-decoration:none}.wrap{width:min(1160px,92vw);margin:0 auto}
.concept{position:sticky;top:0;z-index:50;background:#111;color:#fff;font:500 13px/1.4 var(--bf),system-ui;padding:9px 4vw;display:flex;gap:16px;justify-content:center;align-items:center;flex-wrap:wrap;text-align:center}
.concept a{color:var(--ac);font-weight:600;white-space:nowrap}
nav{display:flex;align-items:center;justify-content:space-between;padding:22px 0}
.brand{display:flex;align-items:center;gap:12px;font:700 20px/1.1 var(--hf);letter-spacing:-.01em}
.mark{width:42px;height:42px;border-radius:12px;background:var(--ac);color:var(--dark);display:grid;place-items:center;font:900 18px var(--hf)}
nav ul{display:flex;gap:28px;list-style:none;padding:0;font-weight:500;font-size:15px;opacity:.85}
.btn{display:inline-flex;align-items:center;gap:10px;padding:15px 24px;border-radius:var(--r);font-weight:600;font-size:16px;transition:transform .2s,box-shadow .2s}
.btn:hover{transform:translateY(-2px)}.btn.pri{background:var(--ac);color:var(--dark);box-shadow:0 10px 30px -10px var(--ac)}.btn.ghost{border:1.5px solid currentColor}
.hero{background:var(--dark);color:#fff;position:relative;overflow:hidden}
.hero .wrap{display:grid;grid-template-columns:1.1fr .9fr;align-items:center;gap:40px;padding:56px 0 96px}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--ac)}
h1{font:var(--hw) clamp(42px,6vw,78px)/1.02 var(--hf);letter-spacing:var(--ht);margin:18px 0 20px}
.hero p.lead{font-size:20px;max-width:30ch;opacity:.82}.cta{display:flex;gap:14px;flex-wrap:wrap;margin-top:34px}
.chips{display:flex;gap:12px;flex-wrap:wrap;margin-top:36px}.chip{display:flex;align-items:center;gap:8px;background:#ffffff12;border:1px solid #ffffff22;padding:9px 14px;border-radius:999px;font-size:14px}
.chip b{color:var(--ac)}.art{width:100%;height:auto}.draw{stroke-dasharray:1200;stroke-dashoffset:1200;animation:d 2.2s .3s ease forwards}@keyframes d{to{stroke-dashoffset:0}}
.bub{animation:f 6s ease-in-out infinite}.b1{animation-delay:-2s}.b2{animation-delay:-4s}@keyframes f{50%{transform:translateY(-12px)}}
.gauge{animation:g 1.8s .2s cubic-bezier(.2,.8,.2,1) both}@keyframes g{from{stroke-dasharray:0 100}}.needle{transform-origin:260px 260px;animation:n 1.8s .2s cubic-bezier(.2,.8,.2,1) both}@keyframes n{from{transform:rotate(-120deg)}}
section{padding:96px 0}.kicker{font-size:14px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--acd)}
h2{font:var(--hw) clamp(32px,4vw,52px)/1.08 var(--hf);letter-spacing:var(--ht);margin:12px 0 14px;max-width:18ch}.sub{opacity:.7;max-width:56ch}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:44px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--r2);padding:28px;transition:transform .25s,box-shadow .25s}.card:hover{transform:translateY(-4px);box-shadow:0 24px 50px -30px #0005}
.card .i{width:48px;height:48px;border-radius:14px;display:grid;place-items:center;background:var(--tint);color:var(--acd);margin-bottom:18px}.card h3{font:700 20px/1.25 var(--hf2)}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:28px;margin-top:44px;counter-reset:s}
.step{border-top:2px solid var(--ink);padding-top:22px}.step:before{counter-increment:s;content:"0" counter(s);font:var(--hw) 44px/1 var(--hf);color:var(--acd);display:block;margin-bottom:12px}
.step h3{font:700 21px/1.25 var(--hf2);margin-bottom:6px}.step p{opacity:.72}
.proof{background:var(--dark);color:#fff;border-radius:calc(var(--r2) + 8px);padding:64px;display:grid;grid-template-columns:auto 1fr;gap:56px;align-items:center}
.big{font:var(--hw) 120px/1 var(--hf);letter-spacing:-.04em;color:var(--ac)}.stars{display:flex;gap:4px;color:var(--ac);margin:8px 0 6px}
.proof h2{max-width:22ch}.proof .sub{opacity:.75}.proof a{margin-top:22px}
.contact{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:40px}.box{background:var(--card);border:1px solid var(--line);border-radius:var(--r2);padding:30px;display:flex;gap:18px;align-items:flex-start}
.box .i{width:50px;height:50px;flex:none;border-radius:14px;display:grid;place-items:center;background:var(--ac);color:var(--dark)}.box small{opacity:.6;font-size:14px;display:block}.box strong{font:700 22px/1.3 var(--hf2)}
.final{background:var(--ac);color:var(--dark);text-align:center;padding:88px 0}.final h2{margin:0 auto 10px}.final .btn{background:var(--dark);color:#fff;margin-top:26px}
footer{background:var(--dark);color:#ffffffaa;font-size:14px;padding:34px 0}footer .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}
.reveal{opacity:0;transform:translateY(24px);transition:opacity .8s,transform .8s}.reveal.on{opacity:1;transform:none}
@media(max-width:860px){nav .btn.pri .t{display:none}nav .btn.pri{padding:12px;border-radius:12px}.brand{font-size:17px;min-width:0}.brand span:last-child{overflow:hidden}h1{font-size:clamp(34px,9.5vw,48px);overflow-wrap:anywhere;hyphens:auto}.hero p.lead{font-size:18px}.hero .wrap{padding:24px 0 64px;gap:24px}.chip{font-size:13px;padding:7px 11px}.concept{font-size:12px}h2{font-size:clamp(28px,7.5vw,40px)}.hero .wrap,.proof,.contact{grid-template-columns:1fr}.grid,.steps{grid-template-columns:1fr}nav ul{display:none}.art{max-width:420px;margin:0 auto}.proof{padding:40px}.big{font-size:88px}section{padding:72px 0}}
"""
THEME_CSS = {
 "trade":"--hw:900;--ht:-.03em;--r:10px;--r2:14px;",
 "clean":"--hw:600;--ht:-.02em;--r:999px;--r2:26px;",
 "garden":"--hw:400;--ht:-.01em;--r:999px;--r2:22px;",
 "auto":"--hw:800;--ht:-.005em;--r:6px;--r2:8px;",
}

def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]

def initials(name):
    w = [x for x in re.split(r"[\s&,.\-]+", name) if x and x[0].isalnum() and x.lower() not in ("llc","inc","ltd","the","and","co","sarl","srl","gmbh","di","de","la","le")]
    return (w[0][0] + (w[1][0] if len(w) > 1 else "")).upper() if w else "•"

def mix(hex_, other, t):
    a = [int(hex_[i:i+2], 16) for i in (1,3,5)]; b = [int(other[i:i+2], 16) for i in (1,3,5)]
    return "#" + "".join(f"{round(x+(y-x)*t):02x}" for x, y in zip(a, b))

def build(lead):
    lang, kind = lead["lang"], lead["kind"]; theme = THEME.get(kind, "trade")
    L = T[lang]; h = int(hashlib.md5(lead["name"].encode()).hexdigest(), 16)
    dark, ac, paper = PAL[theme][h % 4]
    hf_url, hf, bf_url, bf = FONTS[theme]
    acd = mix(ac, "#000000", .35) if theme in ("garden","clean","trade") else ac
    town = lead["town"]; name = lead["name"]
    tw = TRADE_WORD.get(kind, {}).get(lang) or TRADE_WORD.get(kind, {}).get("en", "")
    head, sub = HERO[theme][lang] if lang in HERO[theme] else HERO[theme]["en"]
    head = head.format(trade=tw, town=town).replace("à Le ", "au ")
    services = list(SERV.get(kind, SERV["handy"]).get(lang) or SERV.get(kind, SERV["handy"])["en"])
    if lead.get("country") in ("US", "CA"): services = [x.replace("MOT prep & inspections", "Inspections & tune-ups") for x in services]
    tel = re.sub(r"[^\d+]", "", lead["phone"])
    maps = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f'{name} {lead["address"]} {town}')
    rating = f'{lead["rating"]:.1f}'.replace(".", "," if lang != "en" else ".")
    fmt = lambda s: s.format(name=name, town=town, rating=rating, count=lead["reviews"]).replace("à Le ", "au ")
    stars = "".join(ic("star", 22) for _ in range(5))
    cards = "".join(f'<div class="card reveal"><div class="i">{ic(SVC_ICON[i%6])}</div><h3>{E(s)}</h3></div>' for i, s in enumerate(services))
    steps = "".join(f'<div class="step reveal"><h3>{E(a)}</h3><p>{E(b)}</p></div>' for a, b in L["steps"])
    menu = "".join(f'<li><a href="#{i}">{E(m)}</a></li>' for i, m in zip(["s","h","r","c"], L["menu"]))
    addr = ", ".join(x for x in [lead["address"], town] if x)
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>{E(name)} · concept preview</title>
<meta name="description" content="{E(fmt(L['concept']))}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family={hf_url}&family={bf_url}&display=swap" rel="stylesheet">
<style>:root{{--dark:{dark};--ac:{ac};--acd:{acd};--paper:{paper};--ink:{dark};--card:#fff;--line:{mix(paper,'#000000',.08)};--tint:{mix(ac,'#ffffff',.82)};--hf:"{hf}";--hf2:"{bf}";--bf:"{bf}";{THEME_CSS[theme]}}}{CSS}</style></head><body>
<div class="concept">{E(fmt(L['concept']))} <a href="mailto:{EMAIL}?subject={quote_plus('Website for '+name)}">{E(L['contact'])} →</a></div>
<header class="hero"><div class="wrap" style="display:block;padding:0"><nav><a class="brand" href="#"><span class="mark">{E(initials(name))}</span>{E(name)}</a><ul>{menu}</ul>
<a class="btn pri" href="tel:{tel}" aria-label="{E(L['call'])}">{ic('phone',18)} <span class="t">{E(lead['phone'])}</span></a></nav></div>
<div class="wrap"><div><span class="eyebrow">{ic('pin',16)} {E(fmt(L['local']))}</span><h1>{E(head)}</h1><p class="lead">{E(sub)}</p>
<div class="cta"><a class="btn pri" href="tel:{tel}">{ic('phone',18)} {E(L['call'])}</a><a class="btn ghost" href="#c">{E(L['quote'])} {ic('arrow',18)}</a></div>
<div class="chips"><span class="chip">{ic('star',16)} <b>{rating}</b> {E(L['rating'])}</span><span class="chip"><b>{lead['reviews']}</b> {E(L['reviews'])}</span><span class="chip">{ic('pin',16)} {E(town)}</span></div></div>
{hero_art(theme, ac, dark)}</div></header>
<section id="s"><div class="wrap"><span class="kicker">{E(L['menu'][0])}</span><h2>{E(L['services'])}</h2><p class="sub">{E(L['serv_sub'])}</p><div class="grid">{cards}</div></div></section>
<section id="h" style="padding-top:0"><div class="wrap"><span class="kicker">{E(L['menu'][1])}</span><h2>{E(L['how'])}</h2><div class="steps">{steps}</div></div></section>
<section id="r" style="padding-top:0"><div class="wrap"><div class="proof reveal"><div><div class="big">{rating}</div><div class="stars">{stars}</div></div>
<div><h2>{E(L['proof'])}</h2><p class="sub">{E(fmt(L['proof_sub']))}</p><a class="btn pri" href="{maps}" target="_blank" rel="noopener">{E(L['read'])} {ic('arrow',18)}</a></div></div></div></section>
<section id="c" style="padding-top:0"><div class="wrap"><span class="kicker">{E(L['menu'][3])}</span><h2>{E(fmt(L['area']))}</h2>
<div class="contact"><a class="box reveal" href="tel:{tel}"><span class="i">{ic('phone')}</span><span><small>{E(L['call'])}</small><strong>{E(lead['phone'])}</strong></span></a>
<a class="box reveal" href="{maps}" target="_blank" rel="noopener"><span class="i">{ic('pin')}</span><span><small>{E(L['visit'])}</small><strong>{E(addr)}</strong></span></a></div></div></section>
<div class="final"><div class="wrap"><h2>{E(L['ready'])}</h2><p>{E(L['ready_sub'])}</p><a class="btn" href="tel:{tel}">{ic('phone',18)} {E(lead['phone'])}</a></div></div>
<footer><div class="wrap"><span>© {E(name)}</span><span>{E(L['footer'])}</span></div></footer>
<script>const o=new IntersectionObserver(e=>e.forEach(x=>{{if(x.isIntersecting){{x.target.classList.add('on');o.unobserve(x.target)}}}}),{{threshold:.15}});document.querySelectorAll('.reveal').forEach(el=>o.observe(el))</script>
</body></html>'''

if __name__ == "__main__":
    leads = json.load(open(sys.argv[1]))
    for l in leads:
        d = os.path.join("docs", l["slug"]); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w").write(build(l))
    print(len(leads), "sites")
