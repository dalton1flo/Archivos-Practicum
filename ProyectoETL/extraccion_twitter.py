"""
FASE 1 - EXTRACCION DE DATOS - X / TWITTER (WEB SCRAPING DE NAVEGADOR)
======================================================================

¿Por qué pasamos de Java a Python?
- Java resulta demasiado complejo y verboso para la ingesta de datos, requiriendo un exceso de código repetitivo y compilaciones rígidas.
- Python es un lenguaje rápido y flexible que procesa estructuras tabulares y formatos JSON nativos con pocas líneas de código, acelerando los pipelines de trabajo.

¿Cómo funciona este script?
1. Configura Selenium reutilizando tu perfil normal de Chrome (donde ya
   tienes sesión iniciada), para evitar el bloqueo de seguridad que Google/X
   aplican a navegadores automatizados que intentan iniciar sesión desde cero.
2. Navega de forma autónoma por la URL pública de cada hashtag en X.
3. Utiliza pausas dinámicas para asegurar la renderización y captura los textos mediante XPath.
4. Almacena y consolida la información tabulada directamente en un archivo CSV.

IMPORTANTE: cierra TODAS las ventanas de Chrome (y verifica que no quede
corriendo en segundo plano) antes de ejecutar este script, o fallará porque
el perfil ya estará en uso.
"""

import pandas as pd
import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# Configuración de búsqueda
HASHTAGS_OBJETIVO = ["viral", "trending", "parati", "tendencias2026"]
ARCHIVO_SALIDA = "twitter_raw.csv"

def configurar_driver():
    """
    Crea y configura la instancia de Chrome que Selenium va a controlar,
    reutilizando tu perfil normal (ya logueado) para evitar el bloqueo
    de seguridad de Google/X a navegadores automatizados.
    """
    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    )

    # Reutiliza tu perfil real de Chrome (donde ya iniciaste sesión antes)
    user_data_dir = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "User Data")
    options.add_argument(f"--user-data-dir={user_data_dir}")
    options.add_argument("--profile-directory=Default")

    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def main():
    print("Iniciando extracción estable de X...")
    print("IMPORTANTE: asegúrate de tener Chrome completamente cerrado antes de esto.")
    driver = configurar_driver()
    todos_los_datos = []

    # Como reutilizamos tu perfil ya logueado, normalmente no hace falta
    # iniciar sesión de nuevo. Si de todas formas aparece un login,
    # inicia sesión manualmente y presiona ENTER para continuar.
    driver.get("https://x.com/home")
    time.sleep(3)
    input("Si ves la pantalla de X sin pedir login, presiona ENTER para continuar. "
          "Si te pide login, inicia sesión manualmente y luego presiona ENTER...")

    for hashtag in HASHTAGS_OBJETIVO:
        print(f"Extrayendo: #{hashtag}...")
        url = f"https://x.com/hashtag/{hashtag}?src=hashtag_click"
        driver.get(url)
        
        # Pausa para cargar contenido dinámico de la web (puedes aumentar este tiempo si tu internet es lento)
        time.sleep(8) 
        
        tweets = driver.find_elements("xpath", '//div[@data-testid="tweetText"]')
        print(f"  -> {len(tweets)} elementos de texto encontrados")
        
        for tweet in tweets[:5]: # Captura hasta 5 resultados por hashtag
            todos_los_datos.append({
                "hashtag": hashtag,
                "texto": tweet.text
            })
            
    driver.quit()
    
    # Guardado de resultados en CSV
    if todos_los_datos:
        df = pd.DataFrame(todos_los_datos)
        if os.path.exists(ARCHIVO_SALIDA):
            df.to_csv(ARCHIVO_SALIDA, mode="a", index=False, header=False, encoding="utf-8")
        else:
            df.to_csv(ARCHIVO_SALIDA, index=False, encoding="utf-8")
        print(f"Éxito: Datos guardados en {ARCHIVO_SALIDA}")
    else:
        print("No se encontraron resultados. Recuerda que X exige sesión iniciada; si el navegador se abre, puedes iniciar sesión manualmente para permitir la lectura.")

if __name__ == "__main__":
    main()