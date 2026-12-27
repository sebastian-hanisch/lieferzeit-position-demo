"""Texte der App (Markdown). `ASSUMPTIONS_MARKDOWN` steht wörtlich auch in der README; tests/test_readme.py vergleicht beide."""

INTRO_MARKDOWN = """
Eine Bestellung kommt erst nach **L Perioden** an. Dann steht Bestelltes in der **Pipeline**, und der Zustand der Bestandssteuerung ist nicht mehr nur der Lagerbestand. Die übliche
Abkürzung ist die **Bestandsposition**: Bestand plus alles, was bestellt und noch nicht angekommen ist, abzüglich Rückstand. Eine Zahl statt vieler. Diese Demo fragt, ob diese eine Zahl als
Zustand reicht, und misst es gegen die **exakte Rückwärtsrechnung** (dynamische Programmierung, DP) im Modell: Poisson-Nachfrage mit Mittel 3, Lagerkosten 1 je Stück und Periode,
Strafkosten 4 bis 39 je fehlendem Stück, Bestellkosten 0. „Bestandsposition“ heißt hier **Zustand der DP**, nicht Servicegrad (Anteil erfüllter Nachfrage).

Das Ergebnis hängt an der Fehlmenge. Bei **Rückstand** genügt die Position im Modell (Kostendifferenz zur vollen Pipeline-Rechnung in den 17 gerechneten Zellen, L = 0 bis 3 und L = 4 bei p = 9, höchstens 2,4e-9; L = 5 nicht verglichen). Bei **verlorener Nachfrage** hängt die beste
Bestellmenge in den gerechneten Zellen mit L ≥ 2 nicht nur an der Position; der Verlust durch „nur die Position“ liegt aber in den 20 gerechneten Zellen (L = 1 bis 5, vier Werte von p) bei höchstens 0,67 % der Kosten
(beste gefundene Kurve, obere Schranke). Die einfache **Form** „auf S auffüllen“ verliert dort +0,42 bis +11,14 %. Weiter unten: die **Kernfrage** mit Live-Verdikt, fünf **🔬 Experimente** als Tabs,
**🚧 Wo die Annahmen enden**, der Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""

HOW_MARKDOWN = """
1. **Zustand der DP.** Bei Lieferzeit L gehören zum Zustand der Bestand und die L − 1 Bestellungen, die noch unterwegs sind (die Pipeline). Bei L = 1 ist die Pipeline leer.
2. **Bestandsposition.** Die Summe aus Bestand (bei Rückstand: Nettobestand, also Bestand minus Rückstand) und allem Bestellten. Die Regel „auf S auffüllen“ (Base-Stock) bestellt S minus Position,
   höchstens die Bestellgrenze Q; sie kennt nur die Position. Capped Base-Stock deckelt die Bestellmenge zusätzlich mit einer Kappe.
3. **Warum die Frage offen ist.** Zwei Zustände mit gleicher Position sind nicht gleich: Bestand auf Lager kann schon in der nächsten Periode verkauft werden, Bestelltes nicht. Bei Rückstand
   gleicht sich das aus (Fehlmengen stauen sich und werden später mit der Bestellung gedeckt), bei verlorener Nachfrage verfällt die Fehlmenge. Das **Handbeispiel** unten rechnet genau diesen Mechanismus von Hand;
   die übrigen Tabs messen ihn über Lieferzeiten und Strafkosten.
"""

HAND_MARKDOWN = """
Drei Perioden, Lieferzeit 2, Nachfrage 0, 1 oder 2 mit den Wahrscheinlichkeiten 1/4, 1/2, 1/4, Lagerkosten $h = 1$, Strafkosten $p = 4$, Bestellmenge 0 bis 4. Die Bestellung der Periode 1 kommt zu
Beginn von Periode 3 an und wirkt nur auf deren Kosten. Verglichen werden zwei Zustände mit **derselben Position 1**: **A** (Bestand 1, gestern nichts bestellt) und **B** (Bestand 0, gestern 1 bestellt).
Im Zustand A kann der Bestand in Periode 1 und 2 verkaufen, in B kommt die gestern bestellte Menge erst zu Beginn von Periode 2.
"""

STATE_MARKDOWN = """
Eine Position gilt als **einheitlich**, wenn alle erreichbaren Zustände mit dieser Position (Bestand plus Bestelltes) dieselbe optimale Bestellmenge haben (streng: eine Aktion, die in allen
diesen Zuständen innerhalb 1e-8 optimal ist; in den gerechneten Zellen ergibt die einfache Zählung dieselbe Zahl). **Erreichbar** heißt: die optimale Politik besucht den Zustand im Dauerbetrieb
mit einem Anteil der Zeit über der Schwelle ε (Regler in der Seitenleiste). Die Karte unten gilt für L = 2 und ist live gerechnet; die Balken zeigen die vorgerechneten Zellen für alle Lieferzeiten.
Die Zählung betrifft die **erreichbaren** Zustände, nicht alle Zustände.
"""

RULES_MARKDOWN = """
Vier Regeln werden gegen die exakte DP gemessen; der **Abstand** ist immer in Prozent der Kosten der DP angegeben (Bezug: die DP).
**Base-Stock:** bestelle S minus Position, mindestens 0, höchstens Q; S wird per Suche über alle Werte gewählt. **Capped Base-Stock:** dasselbe, aber höchstens eine Kappe je Periode; (S, Kappe) wird per Suche gewählt.
**Beste Funktion der Position:** eine beliebige Kurve „Bestellmenge je Positionswert“, gefunden per Koordinatenabstieg (lokales Verfahren, exakt ausgewertet): eine **obere Schranke** des Verlusts jeder Regel, die nur die Position kennt.
**Konstante Bestellmenge:** jede Periode dieselbe reelle Menge r (im ganzzahligen Modell nicht ausführbar, für die Konstante also günstig) unterhalb des Mittels 3 (Raster 1/20), unabhängig von Bestand und Position.
"""

COMPARE_MARKDOWN = """
Bei Rückstand lässt sich der Zustand (Nettobestand, Pipeline) auf die Position als eine Zahl verdichten: Die Kosten der Bestellung der Periode t entstehen erst in Periode t + L und hängen nur an der
Position nach der Bestellung. Die Tabelle stellt beide Rechenwege nebeneinander; die letzten beiden Spalten zeigen zum Vergleich die verlorene Nachfrage (Zustand Bestand und Pipeline, Bestellgrenze 8).
Die Kosten der beiden Modelle sind nicht gegeneinander zu lesen: eine Fehlmenge wird verschieden behandelt (verloren gegen nachgeliefert).
"""

LIT_MARKDOWN = """
Zipkins Testbett (Poisson-Nachfrage mit Mittel 5, Lagerkosten 1, Strafkosten 4, 9, 19, 39, Lieferzeit 1 bis 4, verlorene Nachfrage) ist in der Literatur zum Capped Base-Stock die übliche Probe; die Vergleichswerte stammen
aus der Tabelle 1 von van Jaarsveld und Arts (arXiv 2101.07519, Seite 28). Die eigenen Werte kommen aus derselben DP wie oben (hier mit Bestellgrenze 12 und Bestandsgrenze 40) und sind vorgerechnet.
Verglichen wird auf zwei Stellen. Zipkin (2008) und Xin (2021, Capped Base-Stock) sind nur nach dem Abstract zitiert; Xin und Goldberg (2016) ist im Volltext gelesen (arXiv 1409.1499).
"""

LIMITS_TABLE_MARKDOWN = """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Poisson-Nachfrage mit Mittel 3** | Alle Zahlen gelten für dieses Modell. Im Literaturtest (Mittel 5) sind nur DP und die beiden Regeln gerechnet, keine Positionskurve; geometrische Nachfrage ist ab L = 3 nicht nachgerechnet. | – |
| **Lieferzeit L bis 5** | Die gefundene obere Schranke des Verlusts der besten Positionsfunktion wächst in drei von vier p-Reihen mit L (L = 1 bis 5); bei p = 9 sinkt sie von L = 4 auf L = 5, ob das ein Suchartefakt ist, ist nicht geprüft; ob sie für L > 5 weiter wächst, ist nicht gerechnet. | – |
| **Bestellgrenze je Umschalter-Stellung** | Rückstand braucht Q = 13; bei Q = 9 (L = 4, p = 9) liegen 3,8e-3 der Zeit an der Bestellgrenze und die DP-Kosten steigen von 7,1230 auf 7,1237. Verlorene Nachfrage kommt mit Q = 8 aus (im Dauerbetrieb der DP-Politik wird die Bestellgrenze nicht erreicht). | – |
| **Zählung hängt an ε** | Die Zahl der Positionen und damit der Anteil einheitlicher Positionen ändert sich mit der Schwelle (Regler „Schwelle ε“); die Aussage „hängt nicht nur an der Position“ gilt in allen Zellen mit L ≥ 2 bei allen drei Schwellen. | – |
| **Beste Funktion der Position** | Lokales Verfahren: ein entarteter Startwert bleibt hängen. Die Zahl ist eine obere Schranke des Verlusts, kein Beweis, dass keine bessere Kurve existiert. | – |
"""

ASSUMPTIONS_MARKDOWN = """
- **Modell.** Ein Artikel, Poisson-Nachfrage mit Mittel 3 je Periode (Literaturprobe: Mittel 5), Lagerkosten h = 1 je Stück und Periode, Strafe p = 4, 9, 19 oder 39 je fehlendem Stück, Bestellkosten 0. Eine Bestellung der Periode t kommt zu Beginn der Periode t + L an. Alle Zahlen gelten für dieses Modell, nicht allgemein.
- **Grenzen der Rechnung.** Verlorene Nachfrage: Bestellmenge je Periode höchstens 8, Bestand höchstens 26 (L = 5: 28); Anteil der Zeit an der Bestandsgrenze und an der Bestellgrenze in allen 20 Zellen unter 1e-4. Rückstand: Bestellmenge höchstens 13 (Anteil der Zeit an der Bestellgrenze unter 1e-4), Nettobestand −20 bis 34 in der Pipeline-DP, Position −30 bis 45 in der Position-DP; die Nachfrage ist auf 0 bis 16 begrenzt (der Rest der Wahrscheinlichkeit liegt auf 16). Bei L = 4 und p = 9 ist die Pipeline-DP mit Bestellgrenze 9 gerechnet (3,8e-3 der Zeit an der Bestellgrenze), weil 13 den Speicher sprengt.
- **Zählweise „einheitliche Position“.** Gezählt werden die erreichbaren Zustände der optimalen Politik (Aufenthaltsmasse über ε, Start leer). Der Anteil hängt an ε und gilt für erreichbare, nicht für alle Zustände. Gleichstände erklären den Befund nicht: strenge und einfache Zählung geben in allen gerechneten Zellen dieselbe Zahl.
- **Beste Funktion der Position.** Koordinatenabstieg ab Capped Base-Stock und ab der Projektion der DP-Politik; das Ergebnis ist die beste gefundene Kurve und damit eine obere Schranke des Verlusts. Der Abstieg findet bei den beiden aufzählbaren Mini-Instanzen (dort ist der Verlust der besten Positionsfunktion 0) das Minimum, ein entarteter Startwert („alles 2“) bleibt bei +14,6 % hängen (Poisson-Mittel 1,5, L = 2, p = 9).
- **Konstante Bestellmenge.** Reelle Menge r unterhalb des Mittels (Raster 1/20, exakt gelöst, Bestandsgrenze 120). Eine ganzzahlige Menge gleich dem Mittel ist nicht stabil und fehlt deshalb. Aussagen über sehr große Lieferzeiten (Goldberg u. a.: asymptotische Optimalität der konstanten Bestellmenge; Xin und Goldberg (2016): die Lücke fällt exponentiell in L) prüft L ≤ 5 nicht.
- **Vorgerechnet gegen live.** Verlorene Nachfrage: die Zellen mit L = 4 und L = 5 sowie die Suchen nach Capped Base-Stock und der besten Funktion der Position liegen vorgerechnet in `lzp_data.json` (Erzeugung: `scripts/precompute.py`); live gerechnet werden die Karte bei L = 2, das Handbeispiel und die Nachrechnung einer Zelle mit L ≤ 3. Rückstand: Position-DP und Pipeline-DP bis L = 3 live nachrechenbar, L = 4 vorgerechnet. Rechenzeiten hängen von der Last und stehen hier nicht als Zahl.
- **Simulation.** Eigener ganzzahliger Zufallsgenerator (SplitMix64), Pfade starten leer, die ersten 100 Perioden zählen nicht; der Standardfehler ist der des Mittels über die Pfade. Die Übereinstimmung gilt für die geprüften Regeln und Zellen (L ≤ 3).
- **Literaturprobe.** Nur Poisson-Nachfrage, L ≤ 4, 16 der 32 Instanzen der Tabelle (die geometrischen sind nicht gerechnet). Die Abweichungen der Heuristik-Zeilen sind nicht geklärt (vermutet, nicht belegt: eigene Suche auf ganzzahligem S und ganzzahliger Kappe); die Zeile der konstanten Bestellmenge stimmt bei p = 19 und 39 mit keinem eigenen Rechenweg überein und wird nicht verwendet.
"""

MATH_MARKDOWN = r"""
**Lesehilfe.** Gegeben sind die Nachfrage $D$ je Periode (Poisson, unabhängig über die Perioden), die Kosten $h$ und $p$, die Lieferzeit $L$ und die Bestellgrenze $Q$. Gesucht ist die Bestellmenge
$a \in \{0, \dots, Q\}$ je Periode, die die **mittleren Kosten je Periode** minimiert. $(z)^+ = \max(z, 0)$.

| Symbol | Bedeutung |
|---|---|
| $x$ | Bestand zu Periodenbeginn (bei Rückstand: Nettobestand, kann negativ sein) |
| $q^{(1)}, \dots, q^{(L-1)}$ | Pipeline: $q^{(1)}$ kommt zu Beginn der nächsten Periode an |
| $a$ | Bestellmenge der laufenden Periode ($0 \le a \le Q$) |
| $D$ | Nachfrage einer Periode, Poisson mit Mittel 3 |
| $h$, $p$ | Kosten je Rest-Stück bzw. je fehlendem Stück am Periodenende |
| $I$ | Bestandsposition: Bestand plus alles Bestellte |
| $S$ | Anhebungsstufe der Regel „auf S auffüllen“ |
| $g$, $v(\cdot)$ | mittlere Kosten je Periode und relative Wertfunktion |

Kosten einer Periode bei Bestand $x$:

$$\varphi(x) = \mathbb{E}\big[\,h\,(x - D)^+ + p\,(D - x)^+\,\big]$$

Übergang bei **verlorener Nachfrage** (Zustand $s = (x, q^{(1)}, \dots, q^{(L-1)})$; bei $L = 1$ ist $x' = (x - D)^+ + a$):

$$x' = (x - D)^+ + q^{(1)}, \qquad \big(q^{(1)}, \dots, q^{(L-1)}\big)' = \big(q^{(2)}, \dots, q^{(L-1)}, a\big)$$

Übergang bei **Rückstand** (die Pipeline schiebt sich genauso, der Nettobestand darf negativ werden):

$$x' = x - D + q^{(1)}$$

Bestandsposition:

$$I = x + \sum_{i=1}^{L-1} q^{(i)}$$

Optimalitätsgleichung der Durchschnittskosten (gelöst per relativer Wertiteration; zweiter Rechenweg: Politik-Iteration):

$$g + v(s) = \min_{0 \le a \le Q}\Big\{\varphi(x) + \sum_{d \ge 0} \Pr(D = d)\; v\big(s'(s, a, d)\big)\Big\}$$

Bei **Rückstand** zählt als Zustand allein die Position; die Kosten der Bestellung entstehen $L$ Perioden später:

$$I' = I + a - D, \qquad c(I + a) = \mathbb{E}\big[\,\varphi(I + a - D_1 - \dots - D_L)\,\big]$$

Die Regel „auf S auffüllen“ (Base-Stock) und ihre gedeckelte Form (Capped Base-Stock mit Kappe $k$):

$$a = \min\big(Q,\ (S - I)^+\big), \qquad a = \min\big(k,\ Q,\ (S - I)^+\big)$$

Newsvendor-Quantil über $L + 1$ Perioden (bei Rückstand die optimale Anhebungsstufe):

$$S^{*} = \min\Big\{S :\ \Pr\big(D_1 + \dots + D_{L+1} \le S\big) \ge \tfrac{p}{h + p}\Big\}$$

**Literatur.** Zipkin-Testbett und Tabelle der Vergleichswerte: van Jaarsveld, Arts, arXiv 2101.07519 (Tabelle 1, Seite 28). Zipkin (2008) und Xin (2021, Capped Base-Stock): nur Abstract gelesen; Xin, Goldberg (2016): Volltext gelesen.
"""
