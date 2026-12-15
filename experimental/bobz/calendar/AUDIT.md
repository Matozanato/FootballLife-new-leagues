# Audit calendar occupancy from a private export

BobZ96 adapted the original calendar auditor to read a supplied fixture list. No competition feed or roster is bundled. The reader uses the [capacity tools](../capacity/README.md) derived from Matozanato's FL Mod Studio. Powered by FL ModStudio.

From the repository root use Python 3.10+ to run a temporary, entirely synthetic integration test.

~~~powershell
python -B calendar/test_audit_calendar.py
~~~

The test creates fictional table rows, schedules club 1 twice on the same day and assigns a synthetic participant to club 1 and association XAA. It expects one club collision and one possible call-up conflict. Calendar indices 7 and 65543 share a low word but must remain distinct. A repeated identical row counts once. An inconsistent duplicate raises an error.

## Supply your own detached data

Run against an isolated export. The second argument is the directory directly containing Team.bin and PlayerAssignment.bin, either raw or WESYS packed. Keep all inputs and the report private. The output can contain individual keys.

~~~powershell
python -B calendar/audit_calendar.py ../trial/checkpoint.json ../trial/pesdb ../trial/links.csv ../trial/fixtures.json
~~~

1. Group checkpoint rows by regulation and edition. Use the complete calendar index, not a truncated match identifier. Example checkpoint.json follows.

~~~json
{"901":{"2044":{"confrontos":[
  {"indice_no_calendario":7,"mandante":1,"visitante":2,"data":"2044-02-29"},
  {"indice_no_calendario":65543,"mandante":3,"visitante":1,"data":"2044-02-29"}
]}}}
~~~

2. Map each association code to one national team in links.csv. Ensure bit 7 of byte 83 in the team row marks it as national.

~~~text
codigo_fifa;team_ids
XAA;4
XBB;5
~~~

3. Supply international matches as date, home code and away code in fixtures.json. Use the same calendar day convention as the checkpoint.

~~~json
[["2044-02-29","XAA","XBB"]]
~~~

## Read the result

| Output | Interpretation |
|---|---|
| partidas_unicas_com_times | Distinct edition and calendar index pairs with known participants and a date |
| linhas_sem_participantes_ou_data | Skipped rows. Resolve unknown keys and missing dates before accepting the audit. |
| pico_observado | Largest observed number of matches on one date |
| colisoes_mesmo_time_e_data | Team and day collisions with edition, regulation and index for each match |
| partidas_internacionais_projetadas | Distinct supplied international fixtures |
| possiveis_conflitos_clube_selecao | Day, association, participant and club requiring review |

The audit joins assignment records at offsets 4 and 8 to the team key at offset 8. It assumes the assignment snapshot applies throughout the dates under review. It cannot infer actual selections, substitutions, travel or transfers. A warning is a scheduling risk. Confirm the final call-up list independently. No calendar changes are written.
