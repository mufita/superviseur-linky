# Superviseur Linky

Un ESP32 qui affiche sur le téléphone la consommation électrique d'un logement et prévient avant de dépasser la puissance souscrite.

- Puissance en direct, avec alerte à 75 % puis 90 % de la limite
- Coût estimé selon l'offre d'électricité choisie
- CO2 estimé avec le facteur moyen de l'ADEME

État : prototype testé avec des trames Linky simulées. Prochaine étape : essai sur un vrai compteur, à travers un optocoupleur.

Outils : ESP32 (C++), Python, KiCad. Code écrit avec l'aide d'une IA.

Données des offres : comparateur du Médiateur national de l'énergie (energie-info.fr), via Boncourant, Licence Ouverte 2.0.
