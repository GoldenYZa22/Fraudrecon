# Energy fraud check report

10 sites checked, 8 flagged for review.

> Flags are questions for a person to answer, not findings of fraud. Many have innocent explanations, such as an empty property or a faulty meter.

## Sites needing review

| Site | Risk | Score | Rules |
| --- | --- | --- | --- |
| SITE06 | high | 80 | E5, E6 |
| SITE02 | medium | 40 | E1 |
| SITE08 | medium | 40 | E8 |
| SITE09 | medium | 40 | E8 |
| SITE04 | medium | 35 | E3 |
| SITE07 | medium | 35 | E7 |
| SITE03 | medium | 30 | E2 |
| SITE05 | low | 20 | E4 |

## Reasoning

- **E1 Reading went backwards** (SITE02). Because the import meter IMP-02 read 11953 on 2026-06-01 and 11331 on 2026-07-01; and a cumulative reading cannot fall, and no meter exchange is recorded, the meter may have been wound back or tampered with. Inspect the meter and its seals.
- **E5 Generation above capacity** (SITE06). Because the generation meter GEN-06 recorded more than a 4 kW system could produce in 9 of 10 periods; and at worst, 2,507 kWh from 2026-06-01 to 2026-07-01, against a ceiling of about 720 kWh even at a 25% capacity factor (3.5 times the ceiling), generation may be overstated to increase payments. Check the meter and the installed capacity.
- **E6 Export exceeds generation** (SITE06). Because from 2026-01-01 to 2026-11-01 the site exported 21,158 kWh; and it generated only 16,275 kWh in the same period, a site cannot export more than it generates, so one of the meters or the readings is wrong. Check both meters.
- **E8 Equipment at two sites** (SITE08). Because inverter serial INV-5100 is registered at SITE08, SITE09; and one physical item can only be installed in one place, the item may be claimed twice, or moved or resold after theft. Check the serial number on site.
- **E8 Equipment at two sites** (SITE09). Because inverter serial INV-5100 is registered at SITE08, SITE09; and one physical item can only be installed in one place, the item may be claimed twice, or moved or resold after theft. Check the serial number on site.
- **E3 Consumption collapse** (SITE04). Because the import meter IMP-04 used a median of 10.6 kWh a day before; and in the last two periods it used 1.1 and 1.3 kWh a day, below 30% of that, the supply may be bypassing the meter, unless use genuinely changed. Check for a change of occupant and inspect the meter.
- **E7 Generation before installation** (SITE07). Because the generation meter GEN-07 is recorded as installed on 2026-06-15; and it shows readings above zero from 2026-01-01, before that date, the installation date or the readings are wrong, and payments may have started early. Check the installation certificate.
- **E2 Meter stopped** (SITE03). Because the import meter IMP-03 showed 13174 on 6 readings from 2026-06-01 to 2026-11-01; and that is 153 days with no recorded use, the meter may be bypassed or faulty, unless the property was empty. Check occupancy and inspect the meter.
- **E4 Readings look made up** (SITE05). Because 11 of 11 customer readings for the import meter IMP-05 end in 0 or 5; and genuine readings end in each digit about equally often, the readings may be estimates typed in rather than read from the meter. Ask for a photo of the meter or arrange a visit.
