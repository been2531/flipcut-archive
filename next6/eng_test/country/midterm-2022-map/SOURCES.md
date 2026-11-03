# Sources — midterm-2022-map (all primary / public domain; checked 2026-11-03 KST)

| Claim on screen / in narration | Value | Primary source |
|---|---|---|
| 2020 election: Democrats won the House with 222 seats | D 222 (117th Congress, 2021–23) | Clerk of the U.S. House, *Statistics of the Congressional Election of Nov 8, 2022*, party-division table, row 117th (`data/primary/s2022.pdf`) |
| 2022 midterms: Republicans 222, Democrats 213 | R 222 / D 213 (118th) | same table, row 118th |
| 218 needed for a majority | 435 seats → 218 | Clerk of the House (435 Representatives); simple majority |
| "just four more" | 222 − 218 = 4 | arithmetic |
| 35 Senate seats on the 2022 ballot | 34 Class III + Oklahoma special (unexpired term ending Jan 3 2027) | Clerk 2022 statistics (every Senate race listed; CA's two races = same seat, counted once) |
| Only one seat changed parties: Pennsylvania, R → D | PA: Toomey (R, won 2016) → Fetterman (D) 2,751,012 vs Oz 2,487,260 | Clerk 2016 statistics (Class III winners) + Clerk 2020 statistics (AZ special Kelly D; GA special Warnock D, Jan 5 2021 runoff footnote; OK Inhofe R) vs Clerk 2022 statistics (GA Dec 6 2022 runoff footnote: Warnock D) — computed in `data/build_2022_csv.py` |
| Democrats 51 counting independents, Republicans 49 | holdovers 36 D-side + 15 won = 51; 29 + 20 = 49 | U.S. Senate party division: 117th start 48 D / 50 R / 2 I; 118th start 48 D / 49 R / 3 I (senate.gov, Party Division); Clerk table row 118th: D 49, R 49, other 2 |
| 2026: all 435 House seats up | 435 | U.S. Constitution Art. I §2 (2-year terms); Clerk of the House |
| 2026: 35 Senate seats up | 33 Class II + OH and FL specials | senate.gov Senators list (accessed 2026-11-03): 33 Class II senators (terms expire 2027; 13 D, 20 R) + specials for the seats now held by appointees Husted (OH) and Moody (FL) |
| State shapes | — | U.S. Census Bureau, cartographic boundary file cb_2024_us_state_20m (public domain) → `geo_template/assets/election/us_states_cb2024_20m.geojson` |

Description credit line uses agency names only: Clerk of the U.S. House of Representatives, U.S. Senate, U.S. Census Bureau.
Not used: party logos, candidate photos, faces, AP/media graphics.
