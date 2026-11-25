"""Een lijst diep genest gemaakt: blijft hij bestaan als de functie klaar is?

Hoort bij notes/naslag/python-spiekbriefje.md, sectie "Hoe lang een object leeft, en wie erbij kan".
Draaien: uv run python notes/code/voorbeelden/lijst_diep_genest.py

Lijst is een gewone lijst (overerving), met één extra: __del__ draait vlak
voordat Python het object opruimt. Zo zie je wanneer dat gebeurt.
"""


class Lijst(list):
    def __del__(self) -> None:
        print("      >> Python ruimt de lijst op:", list(self))


print("=== A. zonder return ===")


def buiten() -> None:
    def midden() -> None:
        def diep() -> None:
            metingen = Lijst([10.0003, 9.9998])
            print("diep   : lijst gemaakt", metingen)

        def naast() -> None:                    # een andere geneste functie
            print(metingen)

        diep()
        print("midden : diep() is klaar")
        try:
            naast()
        except NameError as fout:
            print("naast  :", fout)

    midden()
    print("buiten : midden() is klaar")


buiten()
try:
    print(metingen)
except NameError as fout:
    print("bestand:", fout)


print()
print("=== B. met return ===")


def buiten_met_return() -> Lijst:
    def midden() -> Lijst:
        def diep() -> Lijst:
            metingen = Lijst([10.0003, 9.9998])
            print("diep   : lijst gemaakt", metingen)
            return metingen                     # de verwijzing gaat mee naar boven

        return diep()

    return midden()


def andere_functie(lijst: Lijst) -> None:       # krijgt hem als argument
    print("andere : via argument", lijst)


bewaard = buiten_met_return()
print("bestand: via return", bewaard)
andere_functie(bewaard)
print("bestand: nu plak ik de sticker 'bewaard' op iets anders")
bewaard = None
print("bestand: klaar")
