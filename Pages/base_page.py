import time
import os
import inspect
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException
from selenium.common.exceptions import ElementClickInterceptedException
from selenium.common.exceptions import ElementNotInteractableException

class ElementClickError(Exception):
    """Raised when clicking an element fails after reaching the maximum number of retries."""


def _obtener_nombre_test():
    for frame in inspect.stack():
        if frame.function.startswith("test_"):
            return frame.function
    return f"toast_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

# ==============================================================================
# 1. VARIANTES DE ESCRIBIR (find_and_send_keys)
# ==============================================================================

def find_and_send_keys(driver, by_locator, value, wait_time=20):
    end_time = time.time() + wait_time
    while True:
        verificar_toast_error(driver, f"antes de escribir en {by_locator}")
        try:
            restante = max(1, end_time - time.time())
            element = WebDriverWait(driver, min(2, restante)).until(
                EC.element_to_be_clickable(by_locator)
            )
            element.send_keys(value)
            return element
        except (ElementNotInteractableException, StaleElementReferenceException, TimeoutException):
            if time.time() >= end_time:
                verificar_toast_error(driver, f"timeout escribiendo en {by_locator}")
                raise TimeoutException(f"No se pudo escribir en {by_locator} tras {wait_time}s")
            time.sleep(0.3)


def find_and_send_keys_with_clear(driver, by_locator, value, wait_time=50):
    """Variante con limpieza: Espera visibilidad, limpia el campo con .clear() y escribe."""
    element = WebDriverWait(driver, wait_time).until(
        EC.visibility_of_element_located(by_locator)
    )
    element.clear()
    element.send_keys(value)
    return element


def find_and_send_keys_with_scroll(driver, by_locator, value, wait_time=50):
    """Variante con Scroll: Espera presencia, centra la pantalla en el elemento, espera visibilidad, limpia y escribe."""
    element = WebDriverWait(driver, wait_time).until(
        EC.presence_of_element_located(by_locator)
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    element = WebDriverWait(driver, wait_time).until(
        EC.visibility_of_element_located(by_locator)
    )
    element.clear()
    element.send_keys(value)
    return element



# ==============================================================================
# 2. VARIANTES DE CLIC (find_and_click / click_js)
# ==============================================================================


def find_and_click(driver, by_locator, wait_time=20):
    end_time = time.time() + wait_time
    while True:
        verificar_toast_error(driver, f"antes de clic en {by_locator}")
        try:
            restante = max(1, end_time - time.time())
            element = WebDriverWait(driver, min(2, restante)).until(
                EC.element_to_be_clickable(by_locator)
            )
            element.click()
            return element
        except (ElementClickInterceptedException, StaleElementReferenceException, TimeoutException):
            if time.time() >= end_time:
                verificar_toast_error(driver, f"timeout en clic {by_locator}")
                raise TimeoutException(f"No se pudo hacer clic en {by_locator} tras {wait_time}s")
            time.sleep(0.3)


def find_and_click_with_retries(driver, by_locator, wait_time=20, retries=3):
    """Variante con reintentos: Maneja excepciones de StaleElementReferenceException volviendo a intentar el clic."""
    attempts = 0
    while attempts < retries:
        try:
            element = WebDriverWait(driver, wait_time).until(
                EC.element_to_be_clickable(by_locator)
            )
            element.click()
            return element
        except StaleElementReferenceException:
            print(f"Advertencia: StaleElementReferenceException. Reintentando clic... Intento {attempts + 1}")
            attempts += 1
            time.sleep(0.5)
    raise ElementClickError(f"No se pudo hacer clic en el elemento {by_locator} después de {retries} intentos.")


def find_and_click_with_scroll(driver, by_locator, wait_time=20):
    """Variante con Scroll: Espera presencia, centra el elemento en pantalla, espera que sea cliqueable y hace clic."""
    element = WebDriverWait(driver, wait_time).until(
        EC.presence_of_element_located(by_locator)
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    element = WebDriverWait(driver, wait_time).until(
        EC.element_to_be_clickable(by_locator)
    )
    element.click()
    return element


def find_and_click_check_disabled(driver, by_locator, wait_time=20):
    """Variante con validación de deshabilitado: Espera que sea cliqueable y asegura mediante una condición lambda que no posea atributos de 'disabled'."""
    element = WebDriverWait(driver, wait_time).until(
        EC.element_to_be_clickable(by_locator)
    )
    WebDriverWait(driver, wait_time).until(
        lambda d: not (
            element.get_attribute("disabled") == "true" or 
            "disabled" in (element.get_attribute("class") or "")
        )
    )
    element.click()
    return element


def find_and_click_via_js(driver, by_locator, wait_time=20):
    """Variante JS Nativo: Espera que sea cliqueable y ejecuta el clic forzado directamente por JavaScript."""
    element = WebDriverWait(driver, wait_time).until(
        EC.element_to_be_clickable(by_locator)
    )
    driver.execute_script("arguments[0].click();", element)
    return element



# ==============================================================================
# 3. VARIANTES DE CHECKBOX
# ==============================================================================

def click_checkbox(driver, locator, wait_time=10):
    try:
        checkbox = WebDriverWait(driver, wait_time).until(
            EC.presence_of_element_located(locator)
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", checkbox)
        driver.execute_script(
            "arguments[0].click(); arguments[0].dispatchEvent(new Event('change'));", 
            checkbox
        )
        print(f"🔵 Hizo clic en el checkbox: {locator}")
    except TimeoutException:
        print(f"❌ No se encontró el checkbox con el localizador: {locator}")
        raise


def Checkbox_Xpath(driver, xpath, wait_time=10):
    """Variante Checkbox Clickable: Espera a que sea cliqueable, centra pantalla y hace clic convencional."""
    try:
        val = WebDriverWait(driver, wait_time).until(EC.element_to_be_clickable(xpath))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", val)
        val.click()
        print(f"Click en el elemento {xpath}")
    except TimeoutException:
        print("No se encontro el Elemento" + str(xpath))
        raise


# ==============================================================================
# 4. VARIANTES DE DESPLEGABLES (seleccionar_opcion_ng_select)
# ==============================================================================

def seleccionar_opcion_ng_select(driver, texto_opcion, wait_time=15, locator_select=None):
    """
    Espera dinámicamente a que carguen las opciones de un ng-select
    (aunque demoren por una llamada al backend) y selecciona la buscada.
    """
    texto_buscado = texto_opcion.strip().lower()

    if locator_select:
        find_and_click(driver, locator_select, wait_time=wait_time)

    def _esperar_y_cliquear_opcion(d):
        # 1. Si todavía está el spinner de carga, seguir esperando
        if d.find_elements(By.CSS_SELECTOR, "ng-dropdown-panel .ng-spinner-loader"):
            return False

        # 2. Buscar solo opciones reales (ignora 'Cargando...' o 'Sin resultados')
        opciones = d.find_elements(
            By.CSS_SELECTOR,
            "ng-dropdown-panel div.ng-option:not(.ng-option-disabled)"
        )
        if not opciones:
            return False

        # 3. Verificar si ya apareció la opción buscada y hacer clic
        for opcion in opciones:
            try:
                if opcion.is_displayed() and texto_buscado in opcion.text.strip().lower():
                    d.execute_script("arguments[0].scrollIntoView({block: 'center'});", opcion)
                    opcion.click()
                    return True
            except (StaleElementReferenceException, ElementClickInterceptedException):
                return False

        return False

    try:
        WebDriverWait(driver, wait_time, poll_frequency=0.3).until(_esperar_y_cliquear_opcion)
        return True
    except TimeoutException:
        raise AssertionError(
            f"❌ Timeout ({wait_time}s): No apareció la opción '{texto_opcion}' en el ng-select."
        )


def seleccionar_opcion_ng_select_with_filter(driver, locator_input, texto_opcion, wait_time=10):
    """NG-Select Filtrado: Interactúa primero escribiendo en el input buscador, desplaza la opción al centro y la selecciona controlando con aserciones."""
    find_and_send_keys(driver, locator_input, texto_opcion, wait_time)
    time.sleep(0.5) 
    try:
        opciones = WebDriverWait(driver, wait_time).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.ng-option"))
        )
        for opcion in opciones:
            if texto_opcion.lower() in opcion.text.lower():
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", opcion)
                opcion.click()
                return True
        raise AssertionError(f"❌ Falló: No se encontró la opción '{texto_opcion}' en el desplegable filtrado.")
    except TimeoutException:
         raise AssertionError(f"❌ Falló: Las opciones del desplegable nunca cargaron al buscar '{texto_opcion}'.")


def seleccionar_opcion_ng_select_js(driver, texto_opcion, wait_time=15):
    """Espera a que cargue la opción específica (ignorando 'Sin ítems' o 'Cargando') y hace clic por JS."""
    texto_buscado = texto_opcion.strip().lower()

    def _buscar_y_cliquear(d):
        opciones = d.find_elements(
            By.CSS_SELECTOR,
            "ng-dropdown-panel div.ng-option:not(.ng-option-disabled)"
        )
        for opcion in opciones:
            try:
                if texto_buscado in opcion.text.strip().lower():
                    d.execute_script("arguments[0].click();", opcion)
                    return True
            except StaleElementReferenceException:
                return False
        return False

    try:
        WebDriverWait(driver, wait_time, poll_frequency=0.3).until(_buscar_y_cliquear)
        return True
    except TimeoutException:
        raise AssertionError(
            f"❌ Timeout ({wait_time}s): No apareció la opción '{texto_opcion}' en el selector."
        )
    


# ==============================================================================
# 5. VARIANTES DE COPIAR IMPORTE
# ==============================================================================


def copiar_y_pegar_importe_6(driver, wait_time=10):
    time.sleep(0.5)
    
    campo_total = WebDriverWait(driver, wait_time).until(
        EC.presence_of_element_located((By.XPATH, "//input[@id='importe6']"))
    )
    valor_copiado = campo_total.get_attribute("value")
    valor_limpio = valor_copiado.replace("$", "").replace(".", "").strip()
    
    for _ in range(3):
        try:
            campo_cobro = WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((By.XPATH, "(//input[@formcontrolname='importe'])[last()]"))
            )
            
            driver.execute_script(
                "arguments[0].value = arguments[1]; "
                "arguments[0].dispatchEvent(new Event('input')); "
                "arguments[0].dispatchEvent(new Event('change'));", 
                campo_cobro, valor_limpio
            )
            return campo_cobro
        except StaleElementReferenceException:
            time.sleep(0.5)
            
    raise StaleElementReferenceException("El campo de cobro cambio en el DOM repetidamente y no se pudo completar la accion.")

def copiar_y_pegar_importe_3(driver, wait_time=10):
    campo_total = WebDriverWait(driver, wait_time).until(
        EC.presence_of_element_located((By.XPATH, "//input[@id='importe3']"))
    )
    valor_copiado = campo_total.get_attribute("value") 
    
    valor_copiado = valor_copiado.replace("$", "").replace(".", "").strip()
    
    campo_cobro = WebDriverWait(driver, wait_time).until(
        EC.presence_of_element_located((By.XPATH, "(//input[@formcontrolname='importe'])[last()]"))
    )
    
    driver.execute_script(
        "arguments[0].value = arguments[1]; "
        "arguments[0].dispatchEvent(new Event('input')); "
        "arguments[0].dispatchEvent(new Event('change'));", 
        campo_cobro, valor_copiado
    )
    return campo_cobro


def copiar_y_pegar_importe_2(driver, wait_time=10):
    """Lee el importe total desde el campo '#importe2' e inyecta el valor en el último campo de cobro activo por JS."""
    campo_total = WebDriverWait(driver, wait_time).until(
        EC.presence_of_element_located((By.XPATH, "//input[@id='importe2']"))
    )
    valor_copiado = campo_total.get_attribute("value") 
    campo_cobro = WebDriverWait(driver, wait_time).until(
        EC.presence_of_element_located((By.XPATH, "(//input[@formcontrolname='importe'])[last()]"))
    )
    driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input'));", campo_cobro, valor_copiado)
    return campo_cobro


# ==============================================================================
# 6. VARIANTES DE VALIDACIÓN DE TEXTOS EN PANTALLA (validar_mensaje)
# ==============================================================================

def validar_mensaje(driver, mensaje_esperado, wait_time=15):
    locator = (By.XPATH, f"//*[contains(text(), '{mensaje_esperado}')]")
    end_time = time.time() + wait_time

    while time.time() < end_time:
        verificar_toast_error(driver, f"esperando '{mensaje_esperado}'")
        elementos = driver.find_elements(*locator)
        if any(el.is_displayed() for el in elementos):
            print(f"✅ Validación exitosa: Se mostró el mensaje '{mensaje_esperado}'.")
            return True
        time.sleep(0.3)

    raise AssertionError(f"❌ Timeout ({wait_time}s): Nunca apareció el mensaje '{mensaje_esperado}'.")


# ==============================================================================
# 7. VARIANTES DE VALIDACIÓN SNACKBAR (DOM Mutation & CSS Selectors)
# ==============================================================================

def validar_mensaje_snackbar(driver, mensaje_exito, timeout=10):
    """Snackbar convencional por CSS: Localiza el contenedor y espera dinámicamente a que el texto coincida."""

    end_time = time.time() + timeout
    texto_capturado = ""
    
    try:
        while time.time() < end_time:
            snackbar = WebDriverWait(driver, 2).until(
                EC.visibility_of_element_located(
                    (By.CSS_SELECTOR, "simple-snack-bar, .mat-mdc-snack-bar-label")
                )
            )
            texto_capturado = snackbar.text.strip()
            
            if mensaje_exito.lower() in texto_capturado.lower():
                print(f"✅ EXITO: {texto_capturado}")
                return snackbar
            
            time.sleep(0.2)
            
        print(f"❌ ERROR DETECTADO EN PANTALLA: {texto_capturado}")
        raise AssertionError(f"Mensaje inesperado: {texto_capturado}")
        
    except TimeoutException:
        if texto_capturado: 
            print(f"❌ ERROR DETECTADO EN PANTALLA: {texto_capturado}")
            raise AssertionError(f"Mensaje inesperado: {texto_capturado}")
        else:
            driver.save_screenshot("fallo_captura_mensaje.png")
            raise AssertionError("No se detectó ningún mensaje Snackbar (Timeout)")


def validar_mensaje_snackbar_async_crear(driver, xpath_boton, mensaje_exito, timeout=5):
    """Snackbar Asíncrono de Creación: Utiliza un MutationObserver nativo de JS capturando el evento al pulsar el botón CREAR."""
    script = f"""
    var callback = arguments[arguments.length - 1];
    var boton = document.evaluate("{xpath_boton}", document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
    
    var observer = new MutationObserver(function(mutations, obs) {{
        var regions = document.querySelectorAll("div[id^='mat-snack-bar-container-live']");
        regions.forEach(function(region) {{
            var text = region.innerText.trim();
            if (text.length > 0) {{
                obs.disconnect();
                callback(text);
            }}
        }});
    }});

    observer.observe(document.body, {{ childList: true, subtree: true }});
    if (boton) {{ boton.click(); }}
    setTimeout(function() {{ observer.disconnect(); callback(null); }}, {timeout * 1000});
    """
    print("🔵 CLICK SEGUNDO BOTON CREAR")
    texto_capturado = driver.execute_async_script(script)
    if texto_capturado:
        if mensaje_exito.lower() in texto_capturado.lower() or "éxito" in texto_capturado.lower():
            print(f"✅ EXITO: {texto_capturado}")
        else:
            print(f"❌ ERROR DETECTADO EN PANTALLA: {texto_capturado}")
            raise AssertionError(f"Fallo en la prueba: Se detectó un error en pantalla: {texto_capturado}")
    else:
        driver.save_screenshot("fallo_captura_mensaje.png")
        print("❌ No se capturó ningún mensaje. Se guardó captura: fallo_captura_mensaje.png")
        raise AssertionError("Fallo en la prueba: No se detectó ningún mensaje de confirmación o error (Timeout)")


def validar_mensaje_snackbar_async_eliminar(driver, xpath_boton, mensaje_exito, timeout=5):
    """Snackbar Asíncrono de Eliminación (Simple Log): Observer de JS que escribe log simple de un clic al eliminar."""
    script = f"""
    var callback = arguments[arguments.length - 1];
    var boton = document.evaluate("{xpath_boton}", document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
    
    var observer = new MutationObserver(function(mutations, obs) {{
        var regions = document.querySelectorAll("div[id^='mat-snack-bar-container-live']");
        regions.forEach(function(region) {{
            var text = region.innerText.trim();
            if (text.length > 0) {{
                obs.disconnect();
                callback(text);
            }}
        }});
    }});

    observer.observe(document.body, {{ childList: true, subtree: true }});
    if (boton) {{ boton.click(); }}
    setTimeout(function() {{ observer.disconnect(); callback(null); }}, {timeout * 1000});
    """
    print("🔵 CLICK SEGUNDO BOTON ELIMINAR")
    texto_capturado = driver.execute_async_script(script)
    if texto_capturado:
        if mensaje_exito.lower() in texto_capturado.lower() or "éxito" in texto_capturado.lower():
            print(f"✅ EXITO: {texto_capturado}")
        else:
            print(f"❌ ERROR DETECTADO EN PANTALLA: {texto_capturado}")
            raise AssertionError(f"Fallo en la prueba: Se detectó un error en pantalla: {texto_capturado}")
    else:
        driver.save_screenshot("fallo_captura_mensaje.png")
        print("❌ No se capturó ningún mensaje. Se guardó captura: fallo_captura_mensaje.png")
        raise AssertionError("Fallo en la prueba: No se detectó ningún mensaje de confirmación o error (Timeout)")


def validar_mensaje_snackbar_async_eliminar_click_click(driver, xpath_boton, mensaje_exito, timeout=5):
    """Snackbar Asíncrono de Eliminación (Doble Log): Observer de JS idéntico con registro en consola de doble clic secuencial."""
    script = f"""
    var callback = arguments[arguments.length - 1];
    var boton = document.evaluate("{xpath_boton}", document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
    
    var observer = new MutationObserver(function(mutations, obs) {{
        var regions = document.querySelectorAll("div[id^='mat-snack-bar-container-live']");
        regions.forEach(function(region) {{
            var text = region.innerText.trim();
            if (text.length > 0) {{
                obs.disconnect();
                callback(text);
            }}
        }});
    }});

    observer.observe(document.body, {{ childList: true, subtree: true }});
    if (boton) {{ boton.click(); }}
    setTimeout(function() {{ observer.disconnect(); callback(null); }}, {timeout * 1000});
    """
    print("🔵 CLICK CLICK SEGUNDO BOTON ELIMINAR")
    texto_capturado = driver.execute_async_script(script)
    if texto_capturado:
        if mensaje_exito.lower() in texto_capturado.lower() or "éxito" in texto_capturado.lower():
            print(f"✅ EXITO: {texto_capturado}")
        else:
            print(f"❌ ERROR DETECTADO EN PANTALLA: {texto_capturado}")
            raise AssertionError(f"Fallo en la prueba: Se detectó un error en pantalla: {texto_capturado}")
    else:
        driver.save_screenshot("fallo_captura_mensaje.png")
        print("❌ No se capturó ningún mensaje. Se guardó captura: fallo_captura_mensaje.png")
        raise AssertionError("Fallo en la prueba: No se detectó ningún mensaje de confirmación o error (Timeout)")


def validar_mensaje_snackbar_async_guardar(driver, xpath_boton, mensaje_exito, timeout=5):
    """Snackbar Asíncrono de Guardado (Log Corto): Observer de JS que registra un log corto al presionar el botón de guardado."""
    script = f"""
    var callback = arguments[arguments.length - 1];
    var boton = document.evaluate("{xpath_boton}", document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
    
    var observer = new MutationObserver(function(mutations, obs) {{
        var regions = document.querySelectorAll("div[id^='mat-snack-bar-container-live']");
        regions.forEach(function(region) {{
            var text = region.innerText.trim();
            if (text.length > 0) {{
                obs.disconnect();
                callback(text);
            }}
        }});
    }});

    observer.observe(document.body, {{ childList: true, subtree: true }});
    if (boton) {{ boton.click(); }}
    setTimeout(function() {{ observer.disconnect(); callback(null); }}, {timeout * 1000});
    """
    print("🔵 CLICK GUARDAR")
    texto_capturado = driver.execute_async_script(script)
    if texto_capturado:
        if mensaje_exito.lower() in texto_capturado.lower() or "éxito" in texto_capturado.lower():
            print(f"✅ EXITO: {texto_capturado}")
        else:
            print(f"❌ ERROR DETECTADO EN PANTALLA: {texto_capturado}")
            raise AssertionError(f"Fallo en la prueba: Se detectó un error en pantalla: {texto_capturado}")
    else:
        driver.save_screenshot("fallo_captura_mensaje.png")
        print("❌ No se capturó ningún mensaje. Se guardó captura: fallo_captura_mensaje.png")
        raise AssertionError("Fallo en la prueba: No se detectó ningún mensaje de confirmación o error (Timeout)")


def validar_mensaje_snackbar_async_guardar_boton(driver, xpath_boton, mensaje_exito, timeout=5):
    """Snackbar Asíncrono de Guardado (Log Extendido): Observer de JS idéntico que registra un log extendido indicando el elemento exacto del botón."""
    script = f"""
    var callback = arguments[arguments.length - 1];
    var boton = document.evaluate("{xpath_boton}", document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
    
    var observer = new MutationObserver(function(mutations, obs) {{
        var regions = document.querySelectorAll("div[id^='mat-snack-bar-container-live']");
        regions.forEach(function(region) {{
            var text = region.innerText.trim();
            if (text.length > 0) {{
                obs.disconnect();
                callback(text);
            }}
        }});
    }});

    observer.observe(document.body, {{ childList: true, subtree: true }});
    if (boton) {{ boton.click(); }}
    setTimeout(function() {{ observer.disconnect(); callback(null); }}, {timeout * 1000});
    """
    print("🔵 CLICK BOTON GUARDAR")
    texto_capturado = driver.execute_async_script(script)
    if texto_capturado:
        if mensaje_exito.lower() in texto_capturado.lower() or "éxito" in texto_capturado.lower():
            print(f"✅ EXITO: {texto_capturado}")
        else:
            print(f"❌ ERROR DETECTADO EN PANTALLA: {texto_capturado}")
            raise AssertionError(f"Fallo en la prueba: Se detectó un error en pantalla: {texto_capturado}")
    else:
        driver.save_screenshot("fallo_captura_mensaje.png")
        print("❌ No se capturó ningún mensaje. Se guardó captura: fallo_captura_mensaje.png")
        raise AssertionError("Fallo en la prueba: No se detectó ningún mensaje de confirmación o error (Timeout)")


def verificar_toast_error(driver, contexto=""):
    """
    Detecta si hay un toast/snackbar de error (texto rojo o clase de error) visible.
    Si aparece, guarda una captura al instante y falla el test.
    """
    script = """
    const selectores = [
        "simple-snack-bar",
        ".mat-mdc-snack-bar-label",
        "div[id^='mat-snack-bar-container-live']"
    ];
    for (const sel of selectores) {
        for (const el of document.querySelectorAll(sel)) {
            const rect = el.getBoundingClientRect();
            const texto = (el.innerText || "").trim();
            if (rect.width === 0 || rect.height === 0 || !texto) continue;

            const nodos = [el, ...el.querySelectorAll("*")];
            const esRojo = nodos.some(nodo => {
                const match = (window.getComputedStyle(nodo).color || "").match(/\\d+/g);
                if (!match || match.length < 3) return false;
                const [r, g, b] = match.map(Number);
                return r > 150 && g < 110 && b < 110;
            });

            const contenedor = el.closest(".mat-mdc-snack-bar-container, .mat-snack-bar-container") || el;
            const clases = (contenedor.className || "").toLowerCase();
            const tieneClaseError = clases.includes("error") || clases.includes("danger") || clases.includes("warn");

            if (esRojo || tieneClaseError) {
                return texto;
            }
        }
    }
    return null;
    """
    texto_error = driver.execute_script(script)
    if texto_error:
        carpeta = "screenshots_errores"
        os.makedirs(carpeta, exist_ok=True)
        nombre_test = _obtener_nombre_test()
        ruta = os.path.join(carpeta, f"{nombre_test}_toast.png")

        driver.save_screenshot(ruta)
        print(f"\n❌ TOAST DE ERROR DETECTADO ({contexto}): {texto_error}")
        print(f"📸 Captura guardada en -> {ruta}")
        raise AssertionError(f"Toast de error en pantalla: '{texto_error}' (Captura: {ruta})")    


# ==============================================================================
# 8. ESTRUCTURA DE CONTROL DE CONTADORES (Clase ContadorSecuencial)
# ==============================================================================

class ContadorSecuencial:
    """Clase encapsuladora para controlar la persistencia de números de control numérico incremental."""
    
    def __init__(self, archivo_contador, min_valor, max_valor):
        self.archivo_contador = archivo_contador
        self.min_valor = min_valor
        self.max_valor = max_valor

    def obtener_siguiente(self):
        try:
            with open(self.archivo_contador, 'r') as f:
                numero_actual = int(f.read().strip())
        except (FileNotFoundError, ValueError):
            numero_actual = self.min_valor

        if numero_actual > self.max_valor:
            numero_actual = self.min_valor
            
        proximo_numero = numero_actual + 1
        with open(self.archivo_contador, 'w') as f:
            f.write(str(proximo_numero))
            
        return str(numero_actual)