# Lieferzeit: reicht die Bestandsposition als Zustand? – Streamlit-Demo

<!-- Nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-lieferzeit-position-demo.streamlit.app/)** -->

Baustein der **Bestandspolitiken** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ein Artikel, eine Entscheidung je Periode („wie viel bestellen“),
Poisson-Nachfrage mit Mittel 3, Lagerkosten h = 1, Strafkosten p = 4, 9, 19 oder 39 je fehlendem Stück, Bestellkosten 0. Der Zustand wächst von Baustein zu Baustein; hier um die **Pipeline**: Eine Bestellung kommt erst nach L Perioden an,
Bestelltes steht unterwegs. Die Demo fragt, ob die **Bestandsposition** (Bestand plus Bestelltes, bei Rückstand abzüglich Rückstand) als Zustand der Bestandssteuerung reicht, und misst es gegen die exakte Rückwärtsrechnung
(dynamische Programmierung, DP). „Bestandsposition“ heißt hier Zustand der DP, nicht Servicegrad. Die Demo `forecast-inventory-demo` kennt Base-Stock nur als Abnehmer einer Prognose, ohne Pipeline-Zustand und ohne verlorene Nachfrage.

## Warum dieses Problem

Die übliche Abkürzung bei Lieferzeit ist die Position: eine Zahl statt Bestand und Pipeline. Bei **Rückstand** ist sie exakt, bei **verlorener Nachfrage** nicht: Bestand auf Lager kann früher verkauft werden als Bestelltes, und eine Fehlmenge verfällt,
statt sich aufzustauen. Die Kernfrage ist, **was das kostet**. Der Befund dreht die naheliegende Erwartung um: Der Zustand kostet höchstens 0,67 % (obere Schranke), die einfache **Form der Regel** „auf S auffüllen“ im Mittel +4,20 % (bis +11,14 %); mit Kappe (Capped Base-Stock) sind es im Mittel +0,74 %.

## Modell

Eine Bestellung der Periode t kommt zu Beginn der Periode t + L an; je Periode fallen h je Rest-Stück und p je fehlendem Stück an. **Verlorene Nachfrage:** Zustand (Bestand, Pipeline), Bestellmenge je Periode höchstens 8, Bestand höchstens 26 (L = 5: 28).
**Rückstand:** Nettobestand (kann negativ werden), Bestellmenge höchstens 13; die Position als eine Zahl hat 76 Werte (−30 bis 45). Formeln im 📐-Expander der App (Übergänge, Kosten, Optimalitätsgleichung, Newsvendor-Quantil über L + 1 Perioden).
Der Umschalter „Fehlmenge“, die Lieferzeit (1 bis 5), p (vier Werte) und die Schwelle ε der erreichbaren Zustände sind Regler; das Mittel ist fest 3.

## Methodik

- **Exakte DP:** relative Wertiteration; zweiter Rechenweg: Politik-Iteration (`policy_iteration`). Kosten einer festen Politik exakt über die stationäre Verteilung der erreichbaren Zustände.
- **Regeln, die nur die Position kennen:** „auf S auffüllen“ (Base-Stock), Capped Base-Stock (zusätzlich eine Kappe je Periode), die **beste gefundene Funktion der Position** (Koordinatenabstieg, jede Auswertung exakt; obere Schranke des Verlusts) und die beste **reelle konstante** Bestellmenge (Raster 1/20, exakt gelöst).
- **Zählweise „einheitliche Position“:** unter den erreichbaren Zuständen (Aufenthaltsmasse über ε, Start leer) hat eine Position eine einheitliche Aktion, wenn alle Zustände mit diesem Wert dieselbe optimale Bestellmenge haben (streng: eine in allen innerhalb 1e-8 optimale Aktion).
- **Rückstand:** Position-DP (76 Zustände) gegen die volle Pipeline-DP (Nettobestand und Pipeline) und gegen die geschlossene Newsvendor-Formel über L + 1 Perioden.
- **Simulation:** eigener ganzzahliger Zufallsgenerator (SplitMix64), Pfade starten leer, Einschwingzeit, Standardfehler des Mittels.
- **Vorgerechnet:** `lzp_data.json` (58 KB, Erzeugung `scripts/precompute.py`) enthält die Messreihe (20 Zellen verlorene Nachfrage, 24 Zellen Rückstand, 16 Zellen Literaturprobe); live gerechnet werden das Handbeispiel (exakte Brüche), die Karte bei L = 2 und die Nachrechnung einzelner Zellen.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen gelten im Modell der Demo (Poisson, Mittel 3, h = 1, Grenzen wie oben), nicht allgemein. „Test“ nennt die Testfunktion in `tests/test_claims.py` (Band oder exakt wie angegeben).

| Frage | Befund | Test |
|---|---|---|
| Rückstand: reicht die Position? | Position-DP und Pipeline-DP liefern dieselben Kosten: größte Differenz 1,3e-10 in den 16 Zellen mit L = 0 bis 3 und vier Werten von p (Band: unter 2e-10), 2,4e-9 bei L = 4, p = 9 mit Bestellgrenze 9 | `test_c1_backorder_position_dp_equals_pipeline_dp_in_all_sixteen_cells`, live `test_c1_live_pipeline_equals_position_dp` (Band 1e-8) |
| Wie stark schrumpft der Zustand? | Von 10.780 Zuständen (L = 3, Nettobestand −20 bis 34, Bestellgrenze 13) auf 76 Positionswerte; beide Zahlen hängen an den gewählten Grenzen | `test_c2_state_counts_pipeline_against_position` |
| Rückstand: hängt die DP-Aktion nur an der Position? | Ja, in 17 von 17 erreichbaren Positionen (ε = 1e-9) in jeder der 17 Zellen mit Pipeline-DP (16 mit L = 0 bis 3, dazu L = 4, p = 9); über alle Zustände ohne Rand 26 von 26 (L = 0, 1), 39 von 39 (L = 2), 52 von 52 (L = 3) | `test_c3_backorder_actions_depend_only_on_the_position`, `test_c3_live_map_backorder_all_positions_uniform` |
| Rückstand: ist Base-Stock die DP-Politik? | Ja, in 24 von 24 Zellen (L = 0 bis 5, vier Werte von p) auf allen erreichbaren Positionen; S ist das Newsvendor-Quantil über L + 1 Perioden | `test_c4_base_stock_is_the_dp_policy_and_s_is_the_newsvendor_quantile_in_24_of_24_cells`, live `test_c4_live_base_stock_equals_dp_for_p9` |
| Verloren: Wie weit liegen die Regeln über der DP? | „Auf S auffüllen“ +0,42 bis +11,14 % (Mittel über die 20 Zellen +4,20 %), Capped Base-Stock +0,06 bis +2,35 % (+0,74 %), beste gefundene Funktion der Position +0,00 bis +0,67 % (+0,18 %); Bezug: die Kosten der DP (Tabelle unten) | `test_lost_table_matches_the_plan_values` (Rundung auf die gedruckten Stellen), `test_c6_spans_and_means_over_the_20_cells` |
| Wie hängt die Base-Stock-Lücke an L und p? | Sie steigt mit L in allen vier p-Reihen und fällt mit p in allen fünf L-Reihen; die Capped-Lücke ist nicht monoton in L (p = 9: +0,10 / +0,69 / +1,63 / +0,82 / +0,36 %); die gefundene obere Schranke des Verlusts der besten Positionsfunktion steigt in drei der vier p-Reihen mit L (nicht bei p = 9: +0,39 % bei L = 4, +0,28 % bei L = 5; ob das ein Suchartefakt ist, ist nicht geprüft) | `test_c7_trends_base_stock_rises_with_l_and_falls_with_p_capped_is_not_monotone` |
| Verloren: hängt die beste Bestellmenge nur an der Position? | Bei L = 1 ist die Position der Zustand (alle Positionen einheitlich). Ab L = 2 in keiner der 16 Zellen mit L = 2 bis 5 (Poisson-Mittel 3, Bestellgrenze 8): bei allen drei Schwellen (ε = 1e-6, 1e-9, 1e-12) hat mindestens eine erreichbare Position keine gemeinsame Aktion (einheitliche Positionen bei p = 9, ε = 1e-9: 7 von 13, 5 von 14, 5 von 16, 4 von 16 für L = 2 bis 5) | `test_c9_all_positions_uniform_only_at_lead_time_one`, `test_lost_table_matches_the_plan_values` |
| Die Zählung hängt an ε | p = 9, L = 3: 4 von 12 (ε = 1e-6), 5 von 14 (1e-9), 7 von 16 (1e-12) einheitliche Positionen | `test_c9_count_depends_on_the_threshold_p9_l3` |
| Erklären Gleichstände den Befund? | Nein: strenge und einfache Zählung geben in allen 20 Zellen bei allen drei Schwellen dieselbe Zahl; auch Toleranz 1e-6 statt 1e-8 ändert die Zahl bei ε = 1e-9 nicht | `test_c9_strict_count_equals_simple_count_in_all_20_cells_and_all_three_thresholds` |
| Wie viel Zeit liegt in Positionen ohne gemeinsame Aktion, was kostet der Zwang? | p = 9, ε = 1e-9, L = 2 bis 5: 47 bis 88 % der Zeit; Zwingt man jede Position auf ihre beste gemeinsame Aktion, kostet das nach einer Schätzung mit der Verteilung der DP 0,02 / 0,26 / 0,32 / 0,28 % der DP-Kosten, exakt ausgewertet 0,015 / 0,25 / 0,39 / 0,28 %; größter Verlust einer Position 0,06 bis 0,16 Kosteneinheiten je Periode; über alle Zustände unterhalb der Bestandsgrenze (auch unerreichbare) sind es 25 von 34, 30 von 42, 34 von 50, 41 von 60 Positionen | `test_c9_time_in_positions_without_a_common_action_p9`, `test_c9_forced_loss_p9_and_all_states_count`, `test_c9_forced_policy_exact_cost_p9` |
| Ist die beste Positionsfunktion eine verlässliche Schranke? | Lokales Verfahren. Handinstanz: alle 729 Funktionen aufgezählt, Minimum gleich DP; Poisson 1,5 (L = 2, p = 9, Bestellgrenze 2): alle 59.049 Funktionen aufgezählt, Minimum gleich DP, der Abstieg findet es ab „alles 0“, ab „alles 2“ bleibt er bei +14,6 % hängen. In den 5 gespeicherten Zellen mit p = 9 enden beide Startwerte am selben Wert | `test_all_729_position_functions_match_the_coordinate_descent` (Orakel), `test_c10_degenerate_start_stays_stuck_on_the_mini_instance`, `test_c10_the_three_starts_of_the_search_end_at_the_same_value_in_the_stored_p9_cells`; die 59.049-Aufzählung: Messung dieser README, nicht im Test (`scripts/measure_extras.py enum`) |
| Konstante Bestellmenge | Beste reelle Menge (im ganzzahligen Modell nicht ausführbar, für die Konstante also günstig) r = 2,40 / 2,60 / 2,70 / 2,80 (p = 4, 9, 19, 39); Abstand zur DP +5,2 bis +130,1 %, fällt mit L in jeder p-Reihe und wächst mit p in jeder L-Reihe (L = 1 bis 5; ein Test des Satzes für L gegen unendlich ist das nicht) | `test_c8_constant_order_gap_falls_with_l_and_rises_with_p`, live `test_c8_live_best_real_constant_quantity_for_p9` |
| Randmasse | Anteil der Zeit an der Bestandsgrenze und an der Bestellgrenze in allen 20 Zellen der verlorenen Nachfrage unter 1e-4; Rückstand mit Bestellgrenze 13: Bestellgrenze 1,6e-5 (unter 1e-4); bei L = 4, p = 9 mit Bestellgrenze 9: 3,8e-3 und DP-Kosten 7,1237 statt 7,1230 | `test_c11_boundary_mass_is_below_1e_minus_4_everywhere`, `test_c11_order_limit_nine_costs_a_little_more_than_thirteen_at_l4_p9` |
| Literaturprobe (Zipkin-Testbett, Poisson Mittel 5) | Optimum: 16 von 16 Zellen auf zwei Stellen gleich der Tabelle von van Jaarsveld und Arts. Base-Stock: 15 von 16 (eine Abweichung 0,01), Capped Base-Stock: 11 von 16 (größte Abweichung 0,01, Ursache nicht geklärt). Mittlere Lücke der eigenen Werte über die 16 Instanzen: Base-Stock 3,69 %, Capped 0,66 % | `test_c12_literature_agreement_counts_and_mean_gaps`, `tests/test_literatur_lieferzeit.py` |
| Live-Nachrechnung gleich Vorrechnung | Die Live-Zelle (L = 1, 2) gibt dieselben Kosten und dieselben (S, Kappe) wie die gespeicherte | `test_c17_live_check_equals_the_stored_cell` |

Weitere Messungen dieser README (nicht im Test, `scripts/measure_extras.py sim`): Simulation gegen exakte Auswertung, p = 9, L = 1 bis 3, DP, bester Base-Stock und bester Capped Base-Stock (9 Fälle), 4 Zufalls-Seeds mit je 4000 Pfaden und 3000 Perioden nach 200 Perioden Einschwingzeit: größte Abweichung 0,69 Standardfehler. Im Test (`test_simulation_matches_the_exact_evaluation_within_four_standard_errors`, Band 4 Standardfehler) laufen kleinere Simulationen.

### Handbeispiel (von Hand gerechnet, im Test mit exakten Brüchen)

Drei Perioden, Lieferzeit 2, Nachfrage 0 / 1 / 2 mit 1/4, 1/2, 1/4, h = 1, p = 4, Bestellmenge 0 bis 4. Kosten einer Periode φ(−1) = 8, φ(0) = 4, φ(1) = 5/4, φ(2) = 1, φ(3) = 2, φ(4) = 3. Zwei Zustände mit **derselben Position 1**: A (Bestand 1, gestern 0) und B (Bestand 0, gestern 1).
Bei verlorener Nachfrage ist die beste Bestellung in A gleich 2 (Kosten der dritten Periode 17/16; Bestellung 1 kostet 79/64), in B gleich 1 (19/16; Bestellung 2 kostet 5/4). Bei Rückstand ist sie in beiden 3 (13/8; Bestellung 2 kostet 75/32, Bestellung 4 kostet 133/64).
Probe mit dem Newsvendor-Quantil: Die Summe dreier Nachfragen ist Binomial(6; 1/2), F(3) = 21/32 liegt unter 0,8, F(4) = 57/64 darüber, also S = 4 (Position 1 plus Bestellung 3). Das Beispiel zeigt den **Mechanismus**; es ist ein Dreiperiodenfall und kein Befund über die stationäre Politik: In der stationären Handinstanz
(12 Zustände) bestellt die DP in A und B gleich (je 1). Tests: `test_three_period_values_lost`, `test_three_period_values_backorder_same_for_both_states`, `test_newsvendor_level_hand_binomial`, `test_stationary_hand_instance_orders_the_same_in_both_example_states`.
Orakel: die Aufzählung aller 3^12 = 531.441 Politiken dieser Instanz (eigene dichte Matrizenrechnung, kein Code der Demo) gibt das Minimum 1,3105590062, gleich Wertiteration und Politik-Iteration (`test_enumeration_of_all_531441_policies_matches_value_and_policy_iteration`).

### Messreihe der verlorenen Nachfrage (20 Zellen)

Mittel 3, Bestellgrenze 8, Bestandsgrenze 26 (L = 5: 28), Abstände in % der DP-Kosten. „einheitlich“: Positionen mit einheitlicher Aktion von den erreichbaren Positionen (ε = 1e-9). „konstant“: beste reelle konstante Bestellmenge. Alle Zahlen vorgerechnet (`lzp_data.json`), L ≤ 3 im Test live nachgerechnet.

| p | L | Zustände | DP-Kosten | Base-Stock | Capped | beste f(Position) | konstant (r) | einheitlich |
|---|---|---|---|---|---|---|---|---|
| 4 | 1 | 27 | 3,155 | +2,19 | +0,40 | +0,00 | +23,7 (2,40) | 9 von 9 |
| 4 | 2 | 243 | 3,400 | +5,42 | +0,26 | +0,02 | +14,8 (2,40) | 7 von 12 |
| 4 | 3 | 2.187 | 3,552 | +7,76 | +0,37 | +0,24 | +9,9 (2,40) | 4 von 13 |
| 4 | 4 | 19.683 | 3,648 | +9,65 | +1,55 | +0,50 | +7,0 (2,40) | 4 von 14 |
| 4 | 5 | 190.269 | 3,712 | +11,14 | +2,35 | +0,67 | +5,2 (2,40) | 4 von 15 |
| 9 | 1 | 27 | 4,252 | +1,75 | +0,10 | +0,00 | +48,1 (2,60) | 10 von 10 |
| 9 | 2 | 243 | 4,749 | +3,35 | +0,69 | +0,01 | +32,6 (2,60) | 7 von 13 |
| 9 | 3 | 2.187 | 5,078 | +5,03 | +1,63 | +0,25 | +24,0 (2,60) | 5 von 14 |
| 9 | 4 | 19.683 | 5,305 | +6,44 | +0,82 | +0,39 | +18,7 (2,60) | 5 von 16 |
| 9 | 5 | 190.269 | 5,468 | +7,63 | +0,36 | +0,28 | +15,2 (2,60) | 4 von 16 |
| 19 | 1 | 27 | 5,252 | +0,71 | +0,06 | +0,00 | +83,1 (2,70) | 11 von 11 |
| 19 | 2 | 243 | 6,020 | +1,65 | +0,69 | +0,05 | +59,8 (2,70) | 6 von 15 |
| 19 | 3 | 2.187 | 6,529 | +3,42 | +0,64 | +0,10 | +47,3 (2,70) | 4 von 15 |
| 19 | 4 | 19.683 | 6,930 | +4,10 | +1,03 | +0,25 | +38,8 (2,70) | 4 von 15 |
| 19 | 5 | 190.269 | 7,250 | +4,88 | +1,53 | +0,37 | +32,7 (2,70) | 3 von 16 |
| 39 | 1 | 27 | 6,164 | +0,42 | +0,13 | +0,00 | +130,1 (2,80) | 12 von 12 |
| 39 | 2 | 243 | 7,155 | +1,38 | +0,50 | +0,04 | +98,3 (2,80) | 10 von 16 |
| 39 | 3 | 2.187 | 7,886 | +1,47 | +0,53 | +0,13 | +79,9 (2,80) | 7 von 17 |
| 39 | 4 | 19.683 | 8,450 | +2,67 | +0,61 | +0,15 | +67,9 (2,80) | 4 von 16 |
| 39 | 5 | 190.269 | 8,928 | +3,00 | +0,55 | +0,24 | +58,9 (2,80) | 4 von 16 |

## Annahmen, Grenzen und bekannte Probleme

- **Modell.** Ein Artikel, Poisson-Nachfrage mit Mittel 3 je Periode (Literaturprobe: Mittel 5), Lagerkosten h = 1 je Stück und Periode, Strafe p = 4, 9, 19 oder 39 je fehlendem Stück, Bestellkosten 0. Eine Bestellung der Periode t kommt zu Beginn der Periode t + L an. Alle Zahlen gelten für dieses Modell, nicht allgemein.
- **Grenzen der Rechnung.** Verlorene Nachfrage: Bestellmenge je Periode höchstens 8, Bestand höchstens 26 (L = 5: 28); Anteil der Zeit an der Bestandsgrenze und an der Bestellgrenze in allen 20 Zellen unter 1e-4. Rückstand: Bestellmenge höchstens 13 (Anteil der Zeit an der Bestellgrenze unter 1e-4), Nettobestand −20 bis 34 in der Pipeline-DP, Position −30 bis 45 in der Position-DP; die Nachfrage ist auf 0 bis 16 begrenzt (der Rest der Wahrscheinlichkeit liegt auf 16). Bei L = 4 und p = 9 ist die Pipeline-DP mit Bestellgrenze 9 gerechnet (3,8e-3 der Zeit an der Bestellgrenze), weil 13 den Speicher sprengt.
- **Zählweise „einheitliche Position“.** Gezählt werden die erreichbaren Zustände der optimalen Politik (Aufenthaltsmasse über ε, Start leer). Der Anteil hängt an ε und gilt für erreichbare, nicht für alle Zustände. Gleichstände erklären den Befund nicht: strenge und einfache Zählung geben in allen gerechneten Zellen dieselbe Zahl.
- **Beste Funktion der Position.** Koordinatenabstieg ab Capped Base-Stock und ab der Projektion der DP-Politik; das Ergebnis ist die beste gefundene Kurve und damit eine obere Schranke des Verlusts. Der Abstieg findet bei den beiden aufzählbaren Mini-Instanzen (dort ist der Verlust der besten Positionsfunktion 0) das Minimum, ein entarteter Startwert („alles 2“) bleibt bei +14,6 % hängen (Poisson-Mittel 1,5, L = 2, p = 9).
- **Konstante Bestellmenge.** Reelle Menge r unterhalb des Mittels (Raster 1/20, exakt gelöst, Bestandsgrenze 120). Eine ganzzahlige Menge gleich dem Mittel ist nicht stabil und fehlt deshalb. Aussagen über sehr große Lieferzeiten (Goldberg u. a.: asymptotische Optimalität der konstanten Bestellmenge; Xin und Goldberg (2016): die Lücke fällt exponentiell in L) prüft L ≤ 5 nicht.
- **Vorgerechnet gegen live.** Verlorene Nachfrage: die Zellen mit L = 4 und L = 5 sowie die Suchen nach Capped Base-Stock und der besten Funktion der Position liegen vorgerechnet in `lzp_data.json` (Erzeugung: `scripts/precompute.py`); live gerechnet werden die Karte bei L = 2, das Handbeispiel und die Nachrechnung einer Zelle mit L ≤ 3. Rückstand: Position-DP und Pipeline-DP bis L = 3 live nachrechenbar, L = 4 vorgerechnet. Rechenzeiten hängen von der Last und stehen hier nicht als Zahl.
- **Simulation.** Eigener ganzzahliger Zufallsgenerator (SplitMix64), Pfade starten leer, die ersten 100 Perioden zählen nicht; der Standardfehler ist der des Mittels über die Pfade. Die Übereinstimmung gilt für die geprüften Regeln und Zellen (L ≤ 3).
- **Literaturprobe.** Nur Poisson-Nachfrage, L ≤ 4, 16 der 32 Instanzen der Tabelle (die geometrischen sind nicht gerechnet). Die Abweichungen der Heuristik-Zeilen sind nicht geklärt (vermutet, nicht belegt: eigene Suche auf ganzzahligem S und ganzzahliger Kappe); die Zeile der konstanten Bestellmenge stimmt bei p = 19 und 39 mit keinem eigenen Rechenweg überein und wird nicht verwendet.

## Ehrliche Grenzen

- Der Befund „die Position kostet höchstens 0,67 %“ ist eine obere Schranke aus einer lokalen Suche, kein Beweis; er gilt für L ≤ 5 und die vier Werte von p, nicht für größere Lieferzeiten. Der Satz (Goldberg u. a.: konstante Bestellmenge asymptotisch optimal für L gegen unendlich; Xin und Goldberg (2016): die Lücke fällt exponentiell in L) wird mit L ≤ 5 nicht geprüft.
- Nicht gerechnet: L > 5, die Positionskurve bei Mittel 5, geometrische Nachfrage ab L = 3 (Zustandsraum zu groß für diese Rechnung).
- Offen: die Ursache der Abweichungen bei Capped Base-Stock in der Literaturprobe und die Zeile der konstanten Bestellmenge der Literatur bei p = 19 und 39 (eigene ganzzahlige Menge 4 gibt 20,27 und 40,27, die Tabelle nennt 15,78 und 18,21).
- Die Aussage „bei Rückstand genügt die Position“ gilt in diesem Modell mit seinen Grenzen; der Vergleich mit der vollen Pipeline-DP ist für L = 4 nur bei p = 9 (Bestellgrenze 9) und für L = 5 gar nicht gerechnet.
- Nicht im Browser mit echtem Mausklick geprüft: die Diagramme der App sind nicht anklickbar; AppTest prüft Presets, alle Regler an den Grenzen, jeden Button und alle Tabs.

## Befunde und Korrekturen gegenüber dem Plan

- Die konstante ganzzahlige Bestellmenge gleich dem Mittel (frühere Vormessungen: +34 bis +80 %) war ein Randartefakt der Bestandsgrenze und fehlt; die Demo zeigt die beste reelle Menge.
- Der Plan nannte für die Pipeline-DP bei L = 4, p = 9 (Bestellgrenze 9) 45.000 Zustände; mit Nettobestand −20 bis 34 sind es 55.000. Differenz zur Position-DP und Zahl der erreichbaren Zustände (14.070) stimmen mit dem Plan überein.
- Die Simulation benutzt SplitMix64 statt des numpy-Stroms (numpy-Ströme sind zwischen Versionen nicht stabil); die gemessene größte Abweichung ist 0,69 Standardfehler.
- Zwangsverlust (Schätzung mit der Verteilung der DP) bei p = 9, L = 5: 0,28 % (Plan: 0,29 %; gleicher Wert 0,2845, anders gerundet); exakt ausgewertet 0,280 %.
- Literaturwerte (Tabelle 1, Seite 28) am 2026-11-10 erneut mit `pdftotext` aus dem arXiv-PDF gelesen: die Zeilen „Optimal“ und der Block p = 39 sind eindeutig; die L = 4-Werte von Base-Stock und Capped Base-Stock bei p = 4, 9, 19 stehen im Textlayout verschoben, ihre Zuordnung ist erschlossen und stimmt mit der eigenen Rechnung überein (dort nicht unabhängig bestätigt). Die Tests benutzen nur die eindeutig gelesenen Zeilen.

## Verifikation

- **Einheiten:** Handbeispiel mit exakten Brüchen (φ-Tabelle, beide Zustände, Rückstand, Newsvendor), Übergänge, Position (`tests/test_algorithm.py`).
- **Orakel:** `tests/test_oracle_lieferzeit_position.py` – Aufzählung aller 531.441 Politiken und aller 729 Positionsfunktionen der Handinstanz (eigene Matrizenrechnung), Position-DP (L = 0 bis 5) und Pipeline-DP (L = 0 bis 2) gegen die geschlossene Newsvendor-Formel (scipy.stats.poisson), Simulation gegen exakte Auswertung (4 Zufalls-Seeds, 4 Standardfehler), konstante Bestellmenge gegen eigene Kette und Simulation.
- **Literatur:** `tests/test_literatur_lieferzeit.py` – 12 Optimalwerte live, 16 gespeichert, Base-Stock p = 39.
- **Eigenschaften:** Skalierung (h, p) mal 2, Monotonie in L und p, Verschiebung bei gleicher Position beim Rückstand (`tests/test_properties.py`).
- **Zweige:** Kappe gleich Bestellgrenze, S sehr groß, Umschalter, ε-Regler, Startwerte des Abstiegs (`tests/test_branches.py`).
- **Randfälle:** Bestellgrenze 0, Nachfrage immer 0, Lieferzeit 1 und 0, Zustandsräume mit einem und zwei Zuständen (`tests/test_edge_cases.py`).
- **Verdikte:** reine Funktionen `verdict_*` in `lzp_evaluation.py`, Schwellen und jede Zahl im Text an handgesetzten Zeilen (`tests/test_verdicts.py`).
- **Behauptungen:** jede Zahl der Tabelle „Befunde“ in `tests/test_claims.py` (gegen die gespeicherten Werte; die Zellen mit L ≥ 4 rechnet der Test nicht neu); Text der App gleich README (`tests/test_readme.py`).
- **Oberfläche:** AppTest-Rauchtest, Presets, Layout, Footer, Laufzeit-Importe.

## Tests

148 Tests (`pytest --collect-only -q tests`); Laufzeit: eine Messung seriell rund 35 Sekunden (lastabhängig); der längste Einzeltest ist die exakte Auswertung der erzwungenen Politik mit rund 6 Sekunden, danach die Aufzählung aller 531.441 Politiken mit rund 3 Sekunden.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App (Kernfrage, fünf Experimente als Tabs, Annahmen, Formeln) |
| `lzp_algorithm.py` | Kern: Nachfrage, Übergänge, MDP (Wertiteration, Politik-Iteration, exakte Auswertung), Modelle, Regeln, Zählweise, konstante Menge, Simulation, Handbeispiel |
| `lzp_constants.py` | Regler-Grenzen, Grenzen der Rechnung, Farben, Presets |
| `lzp_evaluation.py` | Zeilen aus der Messreihe, Live-Rechnungen, Verdikte |
| `lzp_layout.py` | Fester Kopf (Stylesheet) |
| `lzp_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `lzp_scenario.py` | Zugriff auf `lzp_data.json`, Literaturwerte |
| `lzp_texts.py` | Texte der App (Markdown), darunter der Annahmen-Text dieser README |
| `lzp_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `lzp_data.json` | vorgerechnete Messreihe (58 KB) |
| `scripts/precompute.py` | erzeugt `lzp_data.json` (Teile einzeln, wiederholbar) |
| `scripts/measure_extras.py` | Zusatzmessungen der README (Aufzählung 59.049 Funktionen, große Simulation) |
| `scripts/print_table.py` | druckt die Messreihe im Format der README-Tabelle |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `tests/` | Einheiten, Orakel, Literatur, Eigenschaften, Zweige, Randfälle, Verdikte, Claims, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

- **Mittel und Nachfrageverteilung als Regler:** jede Zelle der Messreihe ist vorgerechnet und belegt; ein freier Regler hätte unbelegte Zellen.
- **L > 5, größere Zustandsräume live:** Speicher und Rechenzeit; L = 5 hat 190.269 Zustände und liegt nur vorgerechnet vor.
- **Mehrere Artikel, Bestellkosten, Prognose:** andere Fragen der Reihe.
- **PDF-Export:** die App zeigt Zahlen und Verdikte; ein Export brächte keinen Befund.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die Messreihe neu erzeugen (Minuten, höchstens zwei Prozesse gleichzeitig): `python scripts/precompute.py run --out DIR --parts lost,backorder,zipkin,const`, danach `python scripts/precompute.py assemble --out DIR`.

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Bestandspolitiken: von Base-Stock bis Regelwahl](https://sebastianhanisch.net/konzepte-bestandspolitiken.html).
