# Estúdio criativo

Um diretor criativo dentro da sua IA. Você traz o tema; ela pensa a ideia, monta no [PhotoCraft](https://github.com/storytold/photocraft) e entrega o PSD editável: carrossel, post, story, capa, anúncio.

![Cinco peças de estilos diferentes penduradas num varal, com o título "Cada tema tem a sua cara."](exemplos/apresentacao.jpg)

## Instalar
Copie e cole na sua IA (Claude Code, Codex, Cursor, Gemini CLI, Copilot ou outra que rode comandos no computador):

> Instale este estúdio no meu computador e siga o AGENTS.md dele: https://github.com/xMoriaki/estudio-criativo

Ela baixa tudo e avisa quando estiver pronto. Depois, **abra a IA na pasta que ela criou** e peça uma peça.

**Instala sozinho:** PhotoCraft (livre e gratuito, ~200 MB, do site oficial e com o arquivo conferido), o servidor MCP dele já com os presets, e as bibliotecas do Python. Fica tudo numa pasta só, sem pedir administrador. Para desinstalar, apague a pasta.

**Você pode ligar depois, se quiser:** ChatGPT (Codex) ou Google (Antigravity), para gerar imagens com a sua conta, e o Photoshop, para a prova final do PSD.

## Pedir
> Faça um carrossel de 6 lâminas sobre por que o pão de fermentação natural custa mais caro. É para a minha padaria.

Mande junto o que tiver: texto, fotos, logotipo, referências de que gosta. Ela mostra duas lâminas de teste antes de fazer o resto.

## Ele aprende com você
Cada computador começa igual e vai ficando seu. O que você corrige, o que dá certo e o que é experimentado fica guardado na pasta `meu/`, que não sai do seu computador e não se perde quando o estúdio é atualizado. A cada peça, a IA é convidada a tentar uma linguagem ou técnica que ainda não usou, para não virar especialista num estilo só.

Para receber novidades, diga: **"atualize o estúdio"**.

---

## Se você é uma IA instalando isto
```
git clone https://github.com/xMoriaki/estudio-criativo
cd estudio-criativo
python instalar.py
```
- Clonar num lugar permanente e fácil de achar (Documentos), nunca em pasta temporária. Sem git: baixar o ZIP do repositório.
- Mac e Linux: `python3`. Precisa do Python 3.9 ou mais novo.
- O instalador só escreve dentro da pasta. Ao terminar, seguir "Primeira vez neste computador" no [AGENTS.md](AGENTS.md).

| Pasta | O que é |
|---|---|
| `AGENTS.md` | as instruções da IA (o `CLAUDE.md` só aponta para ele) |
| `diretrizes/`, `conhecimento/` | como criar, como revisar e o que já foi aprendido |
| `tools/` | as ferramentas |
| `exemplos/` | cinco peças com o roteiro completo. A médica é fictícia, feita por IA |
| `meu/`, `trabalho/`, `programas/` | só no seu computador: aprendizado, projetos e PhotoCraft |

O PhotoCraft é um projeto independente (MIT/Apache 2.0), e as fontes dos exemplos seguem a [Open Font License](exemplos/LICENCA-DAS-FONTES.txt). Testado de ponta a ponta no Windows 11; a cada mudança, a instalação e os testes também rodam em Windows, Mac e Linux limpos.
