# CHITUBOX MCP

[English](README.md) · [Français](README.fr.md)

Préparez vos impressions résine depuis Codex sous Windows. Ce serveur MCP indépendant analyse un STL local, ajoute des supports et un socle, puis peut ouvrir le résultat dans CHITUBOX.

> **Expérimental** — Les supports sont fusionnés dans un nouveau STL. Vérifiez chaque couche avant impression. Le serveur ne tranche pas le fichier, ne pilote pas l’imprimante et ne lit pas votre profil de résine.

## Installation

Prérequis sous Windows x64 : [Python 3.13 x64](https://www.python.org/downloads/windows/), [CHITUBOX](https://www.chitubox.com/) et [Codex CLI](https://developers.openai.com/codex/cli/).

1. Téléchargez et décompressez le [ZIP](https://github.com/Slicey49/chitubox-mcp/archive/refs/heads/main.zip).
2. Ouvrez PowerShell dans le dossier contenant `install.ps1`.
3. Exécutez ces commandes

```powershell
python --version
codex --version
.\install.ps1
codex mcp get chitubox
```

Relancez Codex et demandez-lui d’appeler `chitubox.status`. Résultat attendu `installed: true`.

Pour des emplacements personnalisés, adaptez les deux chemins ci-dessous.

```powershell
.\install.ps1 -Python 'C:\Python313\python.exe' -Chitubox 'D:\CHITUBOX\CHITUBOX.exe'
```

Si Windows bloque le script téléchargé, vérifiez son contenu avant de lancer `Unblock-File .\install.ps1`. Le programme installe un serveur stdio pour votre compte et remplace toute entrée Codex nommée `chitubox`.

## Premier essai

> Analyse C:\Models\mini.stl. Prépare des supports depuis le plateau uniquement. Incline de −18° en X et de 8° en Y, puis tourne de 90° en Z. Utilise des pointes de 0,45 mm espacées de 3,5 mm. Vérifie le volume de 140 × 80 × 160 mm et ouvre le résultat dans CHITUBOX.

Remplacez les dimensions par celles de votre machine. L’original est conservé. Le résultat apparaît dans le même dossier sous le nom `mini_supported_<id>.stl`.

## Outils

| MCP | Fonction |
|---|---|
| `status` | Vérifier le chemin de l’exécutable |
| `inspect_stl` | Mesurer les dimensions et le volume géométrique, vérifier les normales et la fermeture |
| `prepare_resin` | Orienter, surélever, ajouter les supports et contrôler le maillage exporté |
| `open_stl` | Demander l’ouverture sans confirmer le contenu de la fenêtre |

Exemple de paramètres pour `prepare_resin`

```json
{
  "path": "C:/Models/mini.stl",
  "tilt_x": -18,
  "tilt_y": 8,
  "yaw": 90,
  "spacing_mm": 3.5,
  "tip_mm": 0.45,
  "lift_mm": 6,
  "plate_only": true,
  "build_mm": [
    140,
    80,
    160
  ],
  "launch": true
}
```

Utilisez des STL locaux de confiance en mm, de 250 Mo maximum et de 400 mm par axe après rotation. Les angles sont en degrés dans l’ordre X, Y, Z. Espacement de 2 à 10 mm, diamètre de pointe de 0,25 à 1 mm et élévation de 4 à 20 mm. Par défaut, yaw vaut 0°, launch vaut false et le volume machine n’est pas contrôlé.

## Avant le tranchage

Le calcul échantillonne les minima locaux et les faces orientées vers le bas. Des îlots peuvent subsister. Le compteur skipped indique les candidats rejetés. Avec plate_only réglé sur false, des piliers peuvent partir de la pièce, y compris à l’intérieur. Vérifiez les accès, les alésages, le drainage, les effets de ventouse, les marges et le profil de résine. Évitez une seconde génération automatique de supports. En cas d’échec, réparez l’original ou ajustez les angles et l’espacement.

## Test et maintenance

Lancez le test local sur un cube sans ouvrir CHITUBOX.

```powershell
& "$env:LOCALAPPDATA\chitubox-mcp\runtime\Scripts\python.exe" .\test_stdio.py
```

Pour mettre à jour, relancez le script depuis la nouvelle archive. Pour désactiver le serveur, utilisez `codex mcp remove chitubox`. Les fichiers locaux restent dans `%LOCALAPPDATA%\chitubox-mcp`.

Projet indépendant utilisant la [CHITUBOX CLI](https://docs.chitubox.com/en-US/chitubox/latest/developer-reference).
