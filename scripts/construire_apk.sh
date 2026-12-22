#!/usr/bin/env bash
# Construit l'application Android à partir de donnees/dictionnaire-hors-ligne.html.
#
# Usage : scripts/construire_apk.sh [numero_de_version]
# Outils (Ubuntu) : apt install aapt apksigner zipalign dalvik-exchange libandroid-23-java default-jdk
#
# La clé de signature est créée au premier lancement dans donnees/signature/. À conserver
# hors du dépôt : sans elle, une nouvelle version ne peut pas remplacer l'ancienne.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=${1:-1}
SDK=${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}
CLE=donnees/signature
SORTIE=donnees/dictionnaire-kinande.apk
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

mkdir -p "$T"/{assets,gen,classes} "$CLE"
cp donnees/dictionnaire-hors-ligne.html "$T/assets/index.html"
cp app/KinandeLecture-OFL.txt donnees/SOURCE.txt "$T/assets/"

aapt package -f -m -0 arsc -J "$T/gen" -F "$T/brut.apk" -M android/AndroidManifest.xml \
    -S android/res -A "$T/assets" -I "$SDK" --version-code "$VERSION" --version-name "$VERSION.0"
javac -nowarn --release 8 -Xlint:-options -cp "$SDK" -d "$T/classes" \
    $(find android/java "$T/gen" -name '*.java')
dalvik-exchange --dex --min-sdk-version=21 --output="$T/classes.dex" "$T/classes"
(cd "$T" && aapt add brut.apk classes.dex >/dev/null)
zipalign -f -p 4 "$T/brut.apk" "$T/aligne.apk"

if [ ! -f "$CLE/cle.p12" ]; then
    (umask 077; head -c 18 /dev/urandom | base64 | tr -d '/+=\n' > "$CLE/mot-de-passe.txt")
    keytool -genkeypair -keystore "$CLE/cle.p12" -storetype PKCS12 -alias dictionnaire \
        -keyalg RSA -keysize 3072 -validity 12000 -dname "CN=Dictionnaire kinande" \
        -storepass:file "$CLE/mot-de-passe.txt"
fi
apksigner sign --ks "$CLE/cle.p12" --ks-key-alias dictionnaire \
    --ks-pass "file:$CLE/mot-de-passe.txt" --out "$SORTIE" "$T/aligne.apk"
rm -f "$SORTIE.idsig"
echo "$SORTIE"
