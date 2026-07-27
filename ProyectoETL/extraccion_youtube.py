"""
FASE 1: EXTRACCIÓN DE YOUTUBE VÍA WEB SCRAPING CON SELENIUM
==============================================================
Reutiliza tu perfil normal de Chrome (donde ya tienes sesión iniciada
en Google/YouTube) para evitar el bloqueo de seguridad que Google aplica
a navegadores automatizados que intentan iniciar sesión desde cero.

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
VIDEOS_POR_HASHTAG = 15
ARCHIVO_SALIDA = "youtube_raw.csv"


def configurar_driver():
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
    print("=========================================================================")
    print(" INICIANDO EXTRACCIÓN DE YOUTUBE VÍA SELENIUM (SIN API KEY)")
    print("=========================================================================")
    print("IMPORTANTE: asegúrate de tener Chrome completamente cerrado antes de esto.")

    driver = configurar_driver()

    # Como reutilizamos tu perfil ya logueado, normalmente no hace falta
    # iniciar sesión de nuevo.
    driver.get("https://www.youtube.com/")
    time.sleep(3)
    input("Si ves YouTube ya con tu cuenta iniciada, presiona ENTER para continuar. "
          "Si te pide login, inicia sesión manualmente y luego presiona ENTER...")

    todos_los_videos = []

    for hashtag in HASHTAGS_OBJETIVO:
        print(f"\nExtrayendo hashtag #{hashtag} de YouTube...")
        url = f"https://www.youtube.com/results?search_query=%23{hashtag}"
        driver.get(url)
        time.sleep(4)

        # Scroll para forzar que carguen más resultados
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

        # NOTA: estos selectores son los que YouTube suele usar para las
        # tarjetas de video en resultados de búsqueda. Si esto encuentra
        # 0 elementos, abre DevTools (F12) sobre un título de video y
        # ajusta el selector "ytd-video-renderer #video-title".
        titulos = driver.find_elements("css selector", "ytd-video-renderer #video-title")
        print(f"  -> {len(titulos)} videos encontrados")

        contador = 0
        for titulo_elem in titulos:
            if contador >= VIDEOS_POR_HASHTAG:
                break
            try:
                texto_titulo = titulo_elem.get_attribute("title") or titulo_elem.text
                enlace = titulo_elem.get_attribute("href")
                video_id = ""
                if enlace and "v=" in enlace:
                    video_id = enlace.split("v=")[-1].split("&")[0]
            except Exception:
                texto_titulo = ""
                video_id = ""

            # Intentamos ubicar el nombre del canal dentro de la misma tarjeta
            try:
                tarjeta = titulo_elem.find_element(
                    "xpath", "./ancestor::ytd-video-renderer"
                )
                autor = tarjeta.find_element(
                    "css selector", "ytd-channel-name #text"
                ).text
            except Exception:
                autor = "Canal_Desconocido"

            if texto_titulo:
                todos_los_videos.append({
                    "id_publicacion": video_id,
                    "autor": autor,
                    "texto_contenido": texto_titulo,
                    "hashtag_origen": hashtag,
                })
                contador += 1

    driver.quit()

    if todos_los_videos:
        df = pd.DataFrame(todos_los_videos)
        df.to_csv(ARCHIVO_SALIDA, index=False, encoding="utf-8")
        print(f"\n¡Éxito! Se guardaron {len(df)} videos en {ARCHIVO_SALIDA}")
    else:
        print("\nNo se encontraron videos. Posibles causas:")
        print(" - YouTube cambió los selectores CSS que usa este script (revisa con F12).")
        print(" - No se completó el login o apareció un captcha.")
        print(" - La búsqueda del hashtag no devolvió resultados visibles.")


if __name__ == "__main__":
    main()