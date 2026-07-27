"""
FASE 1: EXTRACCIÓN DE TIKTOK VÍA WEB SCRAPING CON SELENIUM
============================================================
Reutiliza tu perfil normal de Chrome (donde ya tienes sesión iniciada
en TikTok) para evitar el bloqueo de seguridad a navegadores automatizados
que intentan iniciar sesión desde cero.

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
HASHTAG_OBJETIVO = "viral"
VIDEOS_A_CAPTURAR = 30
ARCHIVO_SALIDA = "tiktok_raw.csv"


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
    print(" INICIANDO EXTRACCIÓN DE TIKTOK VÍA SELENIUM (SIN COOKIES / SIN ADMIN)")
    print("=========================================================================")
    print("IMPORTANTE: asegúrate de tener Chrome completamente cerrado antes de esto.")

    driver = configurar_driver()

    # Como reutilizamos tu perfil ya logueado, normalmente no hace falta
    # iniciar sesión de nuevo.
    driver.get("https://www.tiktok.com/")
    time.sleep(3)
    input("Si ves TikTok ya con tu cuenta iniciada, presiona ENTER para continuar. "
          "Si te pide login, inicia sesión manualmente y luego presiona ENTER...")

    url = f"https://www.tiktok.com/tag/{HASHTAG_OBJETIVO}"
    print(f"\nExtrayendo hashtag #{HASHTAG_OBJETIVO} de TikTok...")
    driver.get(url)
    time.sleep(6)  # espera a que cargue el contenido inicial

    # Scroll para forzar que carguen más videos (TikTok carga por scroll infinito)
    datos_recolectados = []
    intentos_sin_nuevos = 0
    ultimo_conteo = 0

    while len(datos_recolectados) < VIDEOS_A_CAPTURAR and intentos_sin_nuevos < 5:
        # NOTA: estos selectores (data-e2e) son los que TikTok suele usar,
        # pero pueden cambiar. Si esto encuentra 0 elementos, abre las
        # DevTools (F12) en la página del hashtag, inspecciona una tarjeta
        # de video y ajusta el selector de abajo.
        tarjetas = driver.find_elements("css selector", 'div[data-e2e="challenge-item"]')

        datos_recolectados = []
        for tarjeta in tarjetas:
            try:
                enlace = tarjeta.find_element("css selector", "a").get_attribute("href")
                # El href suele tener forma: https://www.tiktok.com/@usuario/video/1234567890
                partes = enlace.rstrip("/").split("/")
                video_id = partes[-1] if len(partes) > 0 else ""
                autor = partes[-3].replace("@", "") if len(partes) >= 3 else "Usuario_TikTok"
            except Exception:
                video_id = ""
                autor = "Usuario_TikTok"

            try:
                descripcion = tarjeta.find_element(
                    "css selector", 'div[data-e2e="challenge-item-desc"]'
                ).text
            except Exception:
                descripcion = ""

            if descripcion:  # solo guardamos si logramos leer texto
                datos_recolectados.append({
                    "video_id": video_id,
                    "author_username": autor,
                    "video_description": descripcion,
                })

        print(f"  -> {len(datos_recolectados)} videos con descripción encontrados hasta ahora...")

        if len(datos_recolectados) == ultimo_conteo:
            intentos_sin_nuevos += 1
        else:
            intentos_sin_nuevos = 0
        ultimo_conteo = len(datos_recolectados)

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)

    driver.quit()

    if datos_recolectados:
        df = pd.DataFrame(datos_recolectados[:VIDEOS_A_CAPTURAR])
        df.to_csv(ARCHIVO_SALIDA, index=False, encoding="utf-8")
        print(f"\n¡Éxito! Se guardaron {len(df)} videos en {ARCHIVO_SALIDA}")
    else:
        print("\nNo se encontraron videos. Posibles causas:")
        print(" - TikTok cambió el atributo 'data-e2e' que usa este script (revisa con F12).")
        print(" - No se completó el login o TikTok mostró un captcha/bloqueo.")
        print(" - El hashtag no tiene contenido público visible sin más interacción.")


if __name__ == "__main__":
    main()