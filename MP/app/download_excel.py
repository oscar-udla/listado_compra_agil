import asyncio
from playwright.async_api import async_playwright
import os

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        print("Navegando al buscador...")
        await page.goto("https://www.mercadopublico.cl/", wait_until="networkidle")
        async with page.expect_popup() as popup_info:
            await page.click("text='Compra Ágil'")
        
        page = await popup_info.value
        await page.wait_for_load_state("networkidle")
        await page.wait_for_timeout(5000)
        
        print("Página del buscador cargada. Ajustando filtros...")
        try:
            # Esperar a que el preloader se vaya
            try:
                await page.wait_for_selector("#preloader", state="hidden", timeout=10000)
            except: pass
            
            # FILTRO: Región de Valparaíso
            print("Aplicando filtro: Región de Valparaíso...")
            await page.click("text='Todas las regiones del país'")
            await page.wait_for_timeout(1000)
            await page.click("role=option >> text='Región de Valparaíso'")
            await page.wait_for_timeout(3000)
            
            # Iniciamos descarga
            print("Iniciando descarga de Excel...")
            async with page.expect_download(timeout=60000) as download_info:
                await page.click("text='Descargar resultados en excel'", force=True)
            
            download = await download_info.value
            current_dir = os.path.dirname(os.path.abspath(__file__))
            root_dir = os.path.dirname(current_dir)
            results_dir = os.path.join(root_dir, "resultados")
            os.makedirs(results_dir, exist_ok=True)
            
            path = os.path.join(results_dir, "compra_agil_results.xlsx")
            await download.save_as(path)
            print(f"Excel guardado en: {path}")
        except Exception as e:
            print(f"Error al descargar: {e}")
            await page.screenshot(path="debug_download_error.png")
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run())
