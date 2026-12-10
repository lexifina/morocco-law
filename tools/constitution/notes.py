"""Write constitution/notes.json: transitional provisions recorded as spent.

    python -X utf8 tools/constitution/notes.py        # stdlib only

A provision is recorded as spent only when its own text ties it to a one-off event and an official source confirms
that the event happened. Article 177 keeps the Constitutional Council in office until the Constitutional Court is
installed; the Constitutional Court's own presentation page states that the Council's term ran from 1994 to 2017 and
that the Court replaced it. That page gives the year, not the day, so no day is recorded. Articles 176 and 178 are not
recorded: no official record of the events they depend on could be reached from here.
"""
import json
from pathlib import Path

COURT = 'https://www.cour-constitutionnelle.ma/Article?id=1&tp=tx&CC=1&Page=Intro'

STATUS = [
    {"provision": "Article 177", "state": "spent",
     "by": "installation of the Constitutional Court, which replaced the Constitutional Council (Council's term 1994-2017)",
     "date": None, "year": 2017, "source": COURT,
     "basis": "own terms (the Constitutional Council continues until the Constitutional Court is installed); event "
              "confirmed by the Constitutional Court's presentation page: « أصدر خلال مدة ولايته (1994-2017) » and "
              "« تم إحداث محكمة دستورية - تحل محل المجلس الدستوري »"},
]


def main():
    out = Path('constitution') / 'notes.json'
    out.write_text(json.dumps({"status": STATUS, "notes": []}, ensure_ascii=False, indent=2) + '\n',
                   encoding='utf-8', newline='\n')
    print(out, len(STATUS), 'status entries')


if __name__ == '__main__':
    main()
