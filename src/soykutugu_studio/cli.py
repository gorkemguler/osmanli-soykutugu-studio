"""Command-line interface for Osmanlı Soykütüğü Stüdyosu (`soykutugu`)."""

from __future__ import annotations

import json
import webbrowser
from pathlib import Path

import click
import uvicorn
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from . import __version__
from .analyzer import analyze_project
from .calendar_conv import convert_gregorian, convert_hijri, convert_rumi
from .parser import parse_csv_bytes, parse_edevlet_pdf, parse_json_payload
from .pdf_engine import build_pdf_report, rasterize_pdf_for_qa
from .plate_builder import crop_fraction, load_rgb, save_pdf_plate, split_spread

console = Console()


def _load_any(path: Path):
    suf = path.suffix.lower()
    if suf == ".pdf":
        return parse_edevlet_pdf(path)
    if suf == ".json":
        return parse_json_payload(path.read_bytes())
    if suf == ".csv":
        return parse_csv_bytes(path.read_bytes())
    raise click.ClickException(f"Desteklenmeyen dosya türü: {suf} (.pdf, .json veya .csv kullanın)")


@click.group()
@click.version_option(__version__, prog_name="soykutugu")
def main() -> None:
    """Osmanlı Soykütüğü Stüdyosu — Yerel e-Devlet Analizi, SVG Soy Ağacı & A4 PDF Motoru."""


@main.command()
@click.option("--host", default="127.0.0.1", show_default=True, help="Dinlenecek yerel adres")
@click.option("--port", default=8765, show_default=True, help="Web Stüdyosu portu")
@click.option("--no-browser", is_flag=True, help="Tarayıcıyı otomatik açma")
def serve(host: str, port: int, no_browser: bool) -> None:
    """Yerel Web Stüdyosunu başlatır (%100 offline, 127.0.0.1)."""
    url = f"http://{host}:{port}"
    console.print(
        Panel.fit(
            f"[bold]Osmanlı Soykütüğü Stüdyosu v{__version__}[/bold]\n"
            f"Yerel adres: [cyan]{url}[/cyan]\n"
            f"[green]🔒 %100 Yerel — hiçbir aile verisi dış sunucuya gönderilmez.[/green]",
            border_style="red",
        )
    )
    if not no_browser:
        webbrowser.open(url)
    uvicorn.run("soykutugu_studio.web.app:app", host=host, port=port, reload=False)


@main.command()
@click.argument("input_path", type=click.Path(exists=True, path_type=Path))
@click.option("-o", "--output", type=click.Path(path_type=Path), help="Çıktı JSON dosyası")
def parse(input_path: Path, output: Path | None) -> None:
    """e-Devlet Alt-Üst Soy PDF/CSV dosyasını doğrulanmış JSON'a çevirir."""
    project = _load_any(input_path)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(project.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        console.print(f"[green]✓ {len(project.rows)} kişi kaydedildi:[/green] {output}")
    else:
        console.print_json(json.dumps(project.model_dump(), ensure_ascii=False))


@main.command()
@click.argument("input_path", type=click.Path(exists=True, path_type=Path))
@click.option("--json-out", is_flag=True, help="Sonucu ham JSON olarak yazdır")
def analyze(input_path: Path, json_out: bool) -> None:
    """Kütük duvarı, kuşak derinliği, BOA arama kelimeleri ve 1905 dilekçelerini analiz eder."""
    project = _load_any(input_path)
    res = analyze_project(project)
    if json_out:
        console.print_json(json.dumps(res, ensure_ascii=False))
        return

    console.print(
        Panel(
            f"[bold]{res['subject']}[/bold] · {res['total_people']} Kişi · {res['max_generation']} Kuşak · En eski yıl: [bold]{res['earliest_year']}[/bold]\n"
            f"Baba soyadları: {', '.join(res['surnames_paternal']) or '—'}\n"
            f"Anne soyadları: {', '.join(res['surnames_maternal']) or '—'}",
            title="Kütük Duvarı Özeti",
            border_style="yellow",
        )
    )
    tbl = Table(title="Kayıtlı Kütük Bölgeleri")
    tbl.add_column("İl / İlçe")
    tbl.add_column("Mahalle / Köy")
    tbl.add_column("Kol")
    tbl.add_column("Kişi", justify="right")
    for reg in res["regions"]:
        tbl.add_row(f"{reg['il']} / {reg['ilce']}", reg["koy"], ", ".join(reg["sides"]) or "Kendisi", str(reg["count"]))
    console.print(tbl)
    console.print(f"\n[bold]BOA Arama Anahtarları:[/bold] {', '.join(res['boa_search_terms'])}")
    console.print(f"[bold]Hazırlanan 1905 Nüfus Müdürlüğü Dilekçesi:[/bold] {len(res['petitions_1905'])} ilçe")


@main.command()
@click.argument("calendar_type", type=click.Choice(["hicri", "rumi", "miladi"], case_sensitive=False))
@click.argument("args", nargs=-1, required=True)
@click.option("--json-out", is_flag=True, help="JSON çıktı")
def tarih(calendar_type: str, args: tuple[str, ...], json_out: bool) -> None:
    """3 yönlü Osmanlıca tarih çevirici (ör. `soykutugu tarih hicri 29 Z 1256`)."""
    cal = calendar_type.lower()
    if cal == "miladi":
        res = convert_gregorian(args[0])
    elif cal == "hicri":
        if len(args) != 3:
            raise click.ClickException("Kullanım: soykutugu tarih hicri <gun|gurre|evail> <ay> <yil>")
        res = convert_hijri(args[0], args[1], int(args[2]))
    else:
        if len(args) != 3:
            raise click.ClickException("Kullanım: soykutugu tarih rumi <gun> <ay> <yil>")
        res = convert_rumi(int(args[0]), args[1], int(args[2]))

    if json_out:
        console.print_json(json.dumps(res, ensure_ascii=False))
        return
    console.print(
        Panel(
            f"[bold]Milâdî:[/bold] {res['miladi']}\n"
            f"[bold]Hicrî :[/bold] {res['hicri']}\n"
            f"[bold]Rûmî  :[/bold] {res['rumi']}",
            title=f"Tarih Çevirisi ({res.get('input', cal)})",
            border_style="green",
        )
    )


@main.command()
@click.argument("image_path", type=click.Path(exists=True, path_type=Path))
@click.option("-o", "--output", required=True, type=click.Path(path_type=Path), help="Çıktı JPEG yolu")
@click.option("--split", type=click.Choice(["full", "right", "left"]), default="full", help="Çift varak bölme")
@click.option("--crop", default=None, help="Oransal kırpma: x0,y0,x1,y1 (ör. 0.05,0.1,0.95,0.9)")
@click.option("--max-width", default=1350, show_default=True, help="Maksimum piksel genişliği")
def plate(image_path: Path, output: Path, split: str, crop: str | None, max_width: int) -> None:
    """Osmanlıca defter görüntüsünden 1:1 PDF kanıt levhası üretir."""
    im = load_rgb(image_path)
    if split == "right":
        im, _ = split_spread(im)
    elif split == "left":
        _, im = split_spread(im)
    if crop:
        x0, y0, x1, y1 = [float(v.strip()) for v in crop.split(",")]
        im = crop_fraction(im, x0, y0, x1, y1)
    saved = save_pdf_plate(im, output, max_width=max_width)
    console.print(f"[green]✓ Levha kaydedildi:[/green] {saved} ({im.width}×{im.height})")


@main.command("build-pdf")
@click.argument("input_path", type=click.Path(exists=True, path_type=Path))
@click.option("-o", "--output", required=True, type=click.Path(path_type=Path), help="Çıktı A4 PDF yolu")
@click.option("--qa-dir", type=click.Path(path_type=Path), default=None, help="Ghostscript görsel QA PNG klasörü")
def build_pdf_cmd(input_path: Path, output: Path, qa_dir: Path | None) -> None:
    """e-Devlet PDF/JSON dosyasından lüks A4 paylaşılabilir PDF raporu üretir."""
    project = _load_any(input_path)
    pdf_path = build_pdf_report(project, output, base_dir=input_path.parent)
    size_kb = pdf_path.stat().st_size // 1024
    console.print(f"[green]✓ A4 PDF raporu üretildi:[/green] {pdf_path} ({size_kb} KB)")
    if qa_dir:
        pages = rasterize_pdf_for_qa(pdf_path, qa_dir)
        console.print(f"[cyan]✓ {len(pages)} sayfa görsel QA için rasterize edildi:[/cyan] {qa_dir}")


if __name__ == "__main__":
    main()
