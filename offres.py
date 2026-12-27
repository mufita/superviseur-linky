"""
Superviseur Linky - prepare la liste des offres d'electricite.

Telecharge le releve public des offres, garde le plus recent, et cree un petit
fichier offres.json lu par la page de la carte.

  py offres.py                      telecharge et cree offres.json
  py offres.py fichier.csv          utilise un fichier deja telecharge

Aucune bibliotheque a installer.
Donnees : Boncourant, Licence Ouverte 2.0, d'apres le comparateur d'offres du
Mediateur national de l'energie (energie-info.fr).
"""
import csv
import io
import json
import os
import sys
import urllib.request

ADRESSE = "https://boncourant.fr/data/offres-fourniture-electricite/offres-particuliers.csv"
SORTIE = "offres.json"
RESEAU = "enedis"
MINIMUM = 50          # en dessous, le releve est sans doute incomplet

COLONNES = ["date_releve", "reseau", "puissance_kva", "option", "fournisseur", "offre",
            "type_prix", "abonnement_mensuel_ttc_eur", "prix_kwh_base_ttc_eur",
            "prix_kwh_hp_ttc_eur", "prix_kwh_hc_ttc_eur", "trv_grille_date_effet",
            "trv_abonnement_mensuel_ttc_eur", "trv_prix_kwh_base_ttc_eur",
            "trv_prix_kwh_hp_ttc_eur", "trv_prix_kwh_hc_ttc_eur"]


def telecharger():
    print("Telechargement des offres...")
    demande = urllib.request.Request(ADRESSE, headers={"User-Agent": "superviseur-linky"})
    with urllib.request.urlopen(demande, timeout=60) as reponse:
        return reponse.read().decode("utf-8-sig")


def nombre(texte, mini, maxi):
    """Renvoie le nombre, ou None s'il manque ou n'est pas plausible."""
    try:
        valeur = float(texte)
    except ValueError:
        return None
    return valeur if mini <= valeur <= maxi else None


def lire_prix(ligne, debut):
    """[abonnement, prix] en Base, [abonnement, prix HP, prix HC] sinon."""
    noms = ["base"] if ligne["option"] == "base" else ["hp", "hc"]
    abonnement = nombre(ligne[debut + "abonnement_mensuel_ttc_eur"], 1, 500)
    prix = [nombre(ligne[f"{debut}prix_kwh_{n}_ttc_eur"], 0.01, 2) for n in noms]
    if abonnement is None or None in prix:
        return None
    return [round(abonnement, 2)] + [round(p, 4) for p in prix]


def preparer(texte):
    lecteur = csv.DictReader(io.StringIO(texte))
    manquantes = [c for c in COLONNES if c not in (lecteur.fieldnames or [])]
    if manquantes:
        raise SystemExit("Le format du fichier a change, colonnes absentes : " + ", ".join(manquantes))

    lignes = [l for l in lecteur if l["reseau"].strip().lower() == RESEAU]
    if not lignes:
        raise SystemExit("Aucune offre trouvee pour le reseau " + RESEAU)
    date = max(l["date_releve"] for l in lignes)

    offres = {"B": {}, "H": {}}          # B = Base, H = heures pleines / creuses
    tarif_bleu = {"date": "", "B": {}, "H": {}}
    deja_vues, ecartees = set(), 0
    for l in lignes:
        if l["date_releve"] != date or l["option"] not in ("base", "hp_hc"):
            continue
        option = "B" if l["option"] == "base" else "H"
        kva = l["puissance_kva"].strip()

        reference = lire_prix(l, "trv_")
        if reference:
            tarif_bleu[option][kva] = reference
            tarif_bleu["date"] = max(tarif_bleu["date"], l["trv_grille_date_effet"])

        prix = lire_prix(l, "")
        if prix is None:
            ecartees += 1
            continue
        offre = [l["fournisseur"].strip(), l["offre"].strip(), l["type_prix"].strip()] + prix
        cle = (option, kva, *offre)
        if cle not in deja_vues:
            deja_vues.add(cle)
            offres[option].setdefault(kva, []).append(offre)

    for option in offres.values():
        for liste in option.values():
            liste.sort(key=lambda o: (o[0].casefold(), o[1].casefold()))

    if len(deja_vues) < MINIMUM:
        raise SystemExit(f"Seulement {len(deja_vues)} offres : releve incomplet, offres.json n'est pas modifie.")
    source = ("Source : comparateur d'offres du M\u00e9diateur national de l'\u00e9nergie "
              f"(energie-info.fr), relev\u00e9 du {date}")
    return {"date": date, "source": source, "trv": tarif_bleu, "offres": offres}, len(deja_vues), ecartees


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8-sig") as f:
            texte = f.read()
    else:
        try:
            texte = telecharger()
        except OSError as e:
            raise SystemExit(f"Telechargement impossible : {e}")

    resultat, total, ecartees = preparer(texte)
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump(resultat, f, ensure_ascii=False, separators=(",", ":"))

    fournisseurs = {o[0] for opt in resultat["offres"].values() for liste in opt.values() for o in liste}
    print(f"Releve du {resultat['date']} : {total} lignes de prix, {len(fournisseurs)} fournisseurs")
    if ecartees:
        print(f"{ecartees} lignes sans prix complet ont ete ignorees")
    print(f"Fichier cree : {os.path.abspath(SORTIE)} ({os.path.getsize(SORTIE) // 1024} Ko)")


if __name__ == "__main__":
    main()
