package app.kinande.dictionnaire;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebSettings;
import android.webkit.WebView;

/** Affiche le dictionnaire, entièrement contenu dans l'application (aucun accès Internet). */
public class MainActivity extends Activity {
    private WebView vue;

    @Override
    protected void onCreate(Bundle etat) {
        super.onCreate(etat);
        vue = new WebView(this);
        vue.setBackgroundColor(getResources().getColor(R.color.fond));
        WebSettings reglages = vue.getSettings();
        reglages.setJavaScriptEnabled(true);
        reglages.setDomStorageEnabled(true); // favoris
        setContentView(vue);
        if (etat == null || vue.restoreState(etat) == null) {
            vue.loadUrl("file:///android_asset/index.html");
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle etat) {
        super.onSaveInstanceState(etat);
        vue.saveState(etat);
    }

    /** Le bouton Retour ferme d'abord la fiche ouverte, puis l'application. */
    @Override
    public void onBackPressed() {
        if (vue.canGoBack()) {
            vue.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        vue.destroy();
        super.onDestroy();
    }
}
