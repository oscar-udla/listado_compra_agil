import asyncio
import pandas as pd
from playwright.async_api import async_playwright
import datetime
import re
import os
import sys

# Asegurar que el script puede importar desde la carpeta app
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
import download_excel

MAX_CONCURRENT_PAGES = 1 # Reducido a 1 para evitar sobrecarga y timeouts

async def get_quotes_count_task(context, item, semaphore, results):
    """Tarea asincrónica robusta con reintentos para obtener cotizaciones."""
    item_id = item['ID']
    max_retries = 5
    
    async with semaphore:
        for attempt in range(1, max_retries + 1):
            page = await context.new_page()
            try:
                url = f"https://buscador.mercadopublico.cl/compra-agil?keyword={item_id}"
                await page.goto(url, wait_until="domcontentloaded", timeout=90000)
                
                try:
                    # Forzar clic en Buscar porque el parámetro de URL no siempre dispara la búsqueda sola en la nueva web
                    await page.wait_for_selector("button:has-text('Buscar')", timeout=30000)
                    await page.click("button:has-text('Buscar')")
                    await page.wait_for_timeout(3000) # Give React time to refresh the list
                    
                    await page.wait_for_selector("text='Revisar detalle'", timeout=60000)
                except:
                    if attempt < max_retries:
                        print(f"   [Reintento {attempt}] {item_id}: No apareció 'Revisar detalle'")
                        await page.close()
                        continue
                    else:
                        item['Cotizaciones Recibidas'] = "No encontrado en búsqueda (tras reintentos)"
                        return

                detail_link = page.locator("text='Revisar detalle'")
                await detail_link.first.click()
                
                await page.wait_for_load_state("domcontentloaded", timeout=90000)
                
                try:
                    await page.wait_for_selector("h1:has-text('cotizaciones')", timeout=60000)
                except:
                    if attempt < max_retries:
                        print(f"   [Reintento {attempt}] {item_id}: No cargó texto en detalle")
                        await page.close()
                        continue

                content = await page.content()
                h1_loc = page.locator("h1:has-text('cotizaciones')")
                if await h1_loc.count() > 0:
                    h1_text = await h1_loc.first.inner_text()
                    match = re.search(r"(\d+)", h1_text)
                    if match:
                        item['Cotizaciones Recibidas'] = f"Se han recibido {match.group(1)} cotizaciones"
                    else:
                        item['Cotizaciones Recibidas'] = h1_text
                else:
                    match = re.search(r"(?:recibido|recibidas)\s+(\d+)\s+cotizaciones|(\d+)\s+cotizaciones\s+(?:recibidas|recibido)", content, re.IGNORECASE)
                    if match:
                        count = match.group(1) or match.group(2)
                        item['Cotizaciones Recibidas'] = f"Se han recibido {count} cotizaciones"
                    else:
                        item['Cotizaciones Recibidas'] = "0 cotizaciones/No encontrado"
                
                loc_direccion = page.locator("xpath=//p[normalize-space(text())='Dirección de entrega']/parent::div/following-sibling::div[1]/p")
                if await loc_direccion.count() > 0:
                    direccion = await loc_direccion.first.inner_text()
                    partes = [p.strip() for p in direccion.split(',')]
                    if len(partes) >= 2:
                        item['Comuna'] = partes[-2]
                    else:
                        item['Comuna'] = direccion
                else:
                    item['Comuna'] = "No encontrada"
                
                actual_url = page.url
                await page.close()
                item['Link Detalle'] = actual_url
                break

            except Exception as e:
                if attempt < max_retries:
                    print(f"   [Reintento {attempt}] {item_id}: {str(e)[:150]}")
                    await page.close()
                    await asyncio.sleep(2)
                else:
                    item['Cotizaciones Recibidas'] = f"Error: {str(e)[:150]}"
                    await page.close()
            finally:
                if attempt == max_retries or 'Cotizaciones Recibidas' in item:
                    results.append(item)
                    print(f"[{len(results)}] Procesado {item_id}: {item['Cotizaciones Recibidas']}")

async def run():
    print("� Paso 0: Descargando base de datos actualizada...")
    try:
        await download_excel.run()
    except Exception as e:
        print(f"⚠️ Error en la descarga: {e}. Intentando continuar con el archivo existente...")

    print("🚀 Iniciando Extracción de Cotizaciones...")
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(current_dir)
    excel_file = os.path.join(root_dir, "resultados", "compra_agil_results.xlsx")
    
    if not os.path.exists(excel_file):
        print(f"Error: {excel_file} no encontrado.")
        return
        
    df = pd.read_excel(excel_file)
    now = datetime.datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    
    # 1. Filtrar solo registros de hoy
    hoy_df = df[df['Fecha de cierre'].str.contains(today_str)].copy()
    
    # 2. Convertir a datetime para filtrar registros FUTUROS (que no han cerrado)
    hoy_df['dt_cierre'] = pd.to_datetime(hoy_df['Fecha de cierre'], format='%Y-%m-%d %H:%M')
    
    # Filtrar: solo los que cierran DESPUÉS de 'ahora'
    pendientes_df = hoy_df[hoy_df['dt_cierre'] > now].copy()
    
    if pendientes_df.empty:
        print(f"No hay registros pendientes para cerrar hoy (posteriores a {now.strftime('%H:%M')}).")
        return
        
    print(f"Encontrados {len(pendientes_df)} registros que cierran hoy DESPUÉS de las {now.strftime('%H:%M')}.")
    
    # Separar Fecha y Hora de cierre para el reporte final
    split_dt = pendientes_df['Fecha de cierre'].str.split(' ', expand=True)
    pendientes_df.insert(4, 'Fecha Cierre', split_dt[0])
    pendientes_df.insert(5, 'Hora Cierre', split_dt[1])
    pendientes_df.drop(columns=['Fecha de cierre', 'dt_cierre'], inplace=True)
    
    items_to_process = pendientes_df.to_dict('records')
    print(f"Procesando {len(items_to_process)} registros con concurrencia de {MAX_CONCURRENT_PAGES}...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        )
        context.set_default_timeout(90000)
        context.set_default_navigation_timeout(90000)
        
        # Session establishment
        init_page = await context.new_page()
        await init_page.goto("https://www.mercadopublico.cl/", wait_until="networkidle")
        await init_page.wait_for_timeout(3000)
        await init_page.close()
        
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_PAGES)
        results = []
        tasks = []
        
        results_dir = os.path.join(root_dir, "resultados")
        excel_dir = os.path.join(root_dir, "resultado_excel")
        os.makedirs(results_dir, exist_ok=True)
        os.makedirs(excel_dir, exist_ok=True)
        # Lógica de versiones: buscar v1, v2, v3...
        version = 1
        time_str = now.strftime("%H-%M")
        while True:
            output_file = os.path.join(results_dir, f"CompraAgil_Valparaiso_{today_str}_{time_str}_v{version}.csv")
            if not os.path.exists(output_file):
                break
            version += 1
        
        async def monitored_task(context, item, semaphore, results):
            await get_quotes_count_task(context, item, semaphore, results)
            if len(results) % 5 == 0:
                pd.DataFrame(results).to_csv(output_file, index=False, encoding='utf-8-sig')
                print(f"💾 Progreso guardado (v{version}): {len(results)}/{len(items_to_process)}")

        for item in items_to_process:
            tasks.append(monitored_task(context, item, semaphore, results))
            
        await asyncio.gather(*tasks)

        final_df = pd.DataFrame(results)
        final_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        
        # Save Excel in the dedicated folder for end users
        excel_filename = f"CompraAgil_Valparaiso_{today_str}_{time_str}_v{version}.xlsx"
        excel_output = os.path.join(excel_dir, excel_filename)
        final_df.to_excel(excel_output, index=False)
        
        print(f"\n✅ Proceso terminado en v{version}:")
        print(f"   - {output_file}")
        print(f"   - {excel_output}")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run())
