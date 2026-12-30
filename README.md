# FZM Blender Tools

Extensões internas da FZM Renovations para **Blender 5.1.2**. Este repositório contém código e as ferramentas de instalação; a geometria fica nos modelos mestre da biblioteca. Os modelos `.blend` e a biblioteca de assets ficam no **Google Drive**, em `Arquivos blender/Biblioteca_3D`.

## Extensões

| Extensão | Versão | Função |
|---|---:|---|
| FZM Builder | 5.1.31 | Paredes, pisos, portas, janelas e acabamentos de reforma; aba da vista 3D: `N > FZM Builder` |
| FZM Tile Panels | 1.0.0 | Painéis retangulares de tile com paginação, tamanhos e grout |

### FZM Builder 5.1.31

- **Update Floor Outline:** ao mover uma parede e fechar novas divisões na mesma atualização, o Builder reconstitui os ambientes existentes pelas paredes atuais antes de criar os novos pisos. Mantém os pisos e acabamentos que já existiam; se as divisões não fecharem ou ficarem ambíguas, não mescla ambientes.

### FZM Builder 5.1.30

- Com o **Shower Area** atualizado, selecione o asset e a(s) parede(s) do Builder que ficam atrás dos nichos. Use **N → FZM Builder → Room Layout → Wall Tiles → Cut Wall for Shower Niches**. O corte acompanha os nichos e só altera as paredes selecionadas, sem aplicar alterações destrutivas e sem AutoCut. **Remove Shower Niche Cut** remove o vínculo nas paredes selecionadas.

### FZM Builder 5.1.29

- Ao arrastar a ponta de uma parede, **S** encaixa só nas arestas e cantos das paredes visíveis do mesmo nível, sem usar rodapés ou outros objetos. Com **Q** ligado, a ponta também encontra o ponto exato de 90° na face de uma parede ainda não conectada. O encaixe continua sem criar conexão automaticamente.

### FZM Builder 5.1.28

- **Door Casing** mantém a moldura tanto na cena 3D como na planta quando a porta faz parte das duas coleções. Para recuperar molduras que sumiram, reaplique o perfil usando **Door Casing → All Doors in This Scene** na cena 3D.

### FZM Builder 5.1.27

- Selecione a folha, a guarnição ou o arco de uma porta e clique com o botão direito. **Edit Door** e os atalhos compatíveis aparecem no primeiro menu, sem abrir um submenu. Os mesmos atalhos ficam em **N → FZM Builder → Room Layout → Doors & Windows → Door Commands**.
- **Flip Door Swing** e **Toggle Double Door** aparecem nas portas de abrir; **Flip Door Side**, quando há uma única folha. O botão azul continua só para abrir e fechar.

### FZM Builder 5.1.20

- O rodapé automático acompanha a ponta real da face da parede nos cantos em meia-esquadria, sem parar antes do encontro. Para corrigir rodapés existentes, reaplique **Add Baseboards → Automatic**.
- O snap das alças de parede usa as quatro arestas e os vértices reais, inclusive nas pontas em ângulo. **S** alterna o snap durante o arraste.
- **Update Floor Outline** leva o piso até a face interna mesmo sem porta. Reconhece cantos em contato físico e preserva o piso se o contorno continuar aberto.
- Uma caixa provisória de **Add Floor** pode ser recuperada ao fechar o contorno se houver um único perímetro identificável. Divisões manuais continuam protegidas.

### FZM Builder 5.1.18

- Para pôr rodapé em uma parede solta, selecione a parede e use **Add Baseboards → Selected Walls** ou o botão direito → **Add/Edit Wall Baseboards**. Não precisa selecionar o piso nem fechar o ambiente.
- Escolha **Side 1**, **Side 2** ou **Both Sides**. **Wrap Free Ends** cobre a espessura na ponta livre, sem avançar em uma parede conectada. O rodapé para na guarnição da porta e não passa pelo revestimento que chega até o piso.
- **Automatic** continua cuidando do perímetro do ambiente. Em um T, interrompe o rodapé onde a divisória entra no cômodo. O modo manual de perímetro fechado passou a se chamar **Selected Perimeter**.
- Os perfis **Colonial** e **Step Bevel** agora são diferentes para rodapé e guarnição. Nas duas guarnições, a borda fina fica voltada para o vão. Para atualizar uma peça já salva, reaplique **Add Baseboards** ou **Door Casing**; abrir o projeto não muda as peças existentes.
- Se for usar **Divide Wall** numa parede longa com rodapé aplicado diretamente, remova esse rodapé antes e reaplique nas duas partes depois de dividir.

### FZM Builder 5.1.16

- **Update Floor Outline** divide o piso entre áreas fechadas também quando a divisória encosta em outra parede. Continua sem sobrescrever um **Divide Floor** manual.
- **Room Layout → Walls → Divide Wall** divide a parede longa na junção em T entre duas paredes selecionadas. O corte é explícito e não acontece enquanto se desenha. Guarde paredes de projeto em cópia antes de testar. O comando recusa cortes através de vãos e paredes com revestimentos ou anexos que não podem ser transferidos com segurança.
- Ao arrastar a alça central de uma parede, trave em **X** ou **Y**, aponte para o lado desejado, digite só a distância na unidade do projeto e confirme com **Enter**. **Esc** cancela.
- **Wall Tiles** é o novo nome da **Shower Area**. Novos revestimentos têm espessura ajustável, inicialmente 1/2″. Revestimentos antigos mantêm a espessura anterior até que você altere o campo Lining Thickness.
- Rodapés existentes interrompem só no trecho em que o revestimento chega ao piso, respeitando **Wall Divider**, guarnições e a face oposta.

### FZM Builder 5.1.15

- **Floor Finish → Catalog** e **Shower Area → Tile Finish** têm seis acabamentos procedurais: branco com veios cinza, cinza, branco com veios bege, terrazzo claro, branco e cinza escuro. O catálogo não inclui fotos ou materiais oficiais da Besso.
- **Floor Tile Layout → Tile Shape** e **Shower Area → Tile Shape** separam formato e acabamento. Além do retangular há quadrado, hexagonal e penny round, com tamanho e juntas ajustáveis.
- O piso aceita uma foto local em **Floor Finish → Local Image**. Na parede do box, escolha **Custom Color or Photo → Tile-Face Photo** para importar a face de uma peça. As imagens importadas são incorporadas ao salvar o projeto.
- Nos pisos de madeira do catálogo, **Floor Finish → Board Angle** gira só o acabamento (0° por padrão). **Herringbone** alterna a paginação de tábuas corridas para espinha de peixe. Com **Floor Tile Layout** ativo, selecione **No Tile Layout** lá para mostrar as juntas da madeira.

### FZM Builder 5.1.14

- **Update Floor Outline** recorta o piso original ao encontrar um perímetro interno fechado e cria um piso separado para cada ambiente. Acabamento, paginação e **Paint Room Walls** funcionam por piso. Rodapés existentes são recalculados com os cortes de portas e molduras.
- No vão, os pisos encontram-se no centro da folha fechada ou, em um **Open**, no meio da parede. O arco 2D de portas de abrir segue a folha de verdade, fica acima do piso e mantém as anotações na vista de planta.
- O arraste de paredes encaixa em cantos, arestas e no esquadro dos vizinhos conectados. No arraste, **S** alterna o snap em paredes, **Q** alterna o esquadro, **X/Y** trava no eixo e **Ctrl** encaixa na grade. O snap não cria conexões novas sozinho.
- A barra **T** da vista 3D, em modo Objeto, tem atalhos para parede interna, porta de abrir e janela 3D. Selecione a ferramenta e depois clique na vista; os demais controles continuam no painel **N**.
- Inclui os estilos de porta da versão de teste 5.1.13 e usa **FZM Builder** também no menu superior.

## Instalação manual para teste

No Blender, use **Edit → Preferences → Get Extensions → Install from Disk** e escolha o ZIP da extensão ativa. Para uso normal, prefira o repositório remoto abaixo.

## Publicação e atualizações remotas

O workflow em `.github/workflows/pages.yml` constrói os pacotes com Blender 5.1.2, gera o `index.json` oficial de repositório de extensões e publica como GitHub Pages **após configurar Pages com fonte GitHub Actions**, num repositório acessível ao Blender (público sem autenticação).

No Blender: `Edit > Preferences > Get Extensions > Repositories > + > Add Remote Repository`, usando `https://felipezabeu.github.io/FZM-Blender-Tools/index.json`. A nova versão será detectada após sincronização e exigirá confirmação para instalar.

Para migrar uma instalação anterior feita por ZIP, salve uma cópia do projeto e deixe o Home Builder original desativado. Desative a cópia local do FZM Builder antes de habilitar a versão do repositório remoto. Mantenha somente uma instância ativa; a integração ainda utiliza os mesmos IDs dos operadores do Home Builder original. Depois da configuração inicial, use a sincronização e a atualização de extensões do próprio Blender.

## Pintura de portas, molduras e rodapés no FZM Builder

- **N → FZM Builder → Room Layout → Doors & Windows → Door Paint:** selecione uma porta 3D ou uma parte dela. Marque **Paint Door Leaf** para mudar a folha sem alterar ferragens, vidro ou espelho. Em **Casing Color**, escolha **Keep Existing**, **Same as Door** ou **Different Color**. Dá para mudar só a moldura deixando **Paint Door Leaf** desmarcado.
- **N → FZM Builder → Room Layout → Floor & Ceiling → Baseboard Paint:** selecione o rodapé, o piso do cômodo ou, para rodapés anexados diretamente à parede, a própria parede.
- Os dois comandos aceitam **HEX**, **RGB** ou **Palette**. Use **Selection** ou **All in Scene**; **Use Default White** restaura o branco. Peças novas continuam brancas por padrão. Para ver o resultado, use **Material Preview**.

## Tetos e iluminação no FZM Builder

- Em **Room Layout → Floor & Ceiling → Add Ceiling**, o Builder cria um teto por ambiente fechado. Para dividir um teto antigo depois de adicionar paredes, selecione-o e clique em **Update Ceiling Outline**. A atualização mantém a altura e o acabamento existentes.
- Em **Lighting → Add Room Lights**, escolha **4″ Recessed Pot Light**, **Round Flush Mount** ou **Custom Point**. Selecione a linha da luz para mover a luminária inteira. O aro acompanha e não bloqueia o próprio feixe.
- Desde a **5.1.34**, o feixe **Wide** abre a 180°. Em **Update Room Lights**, selecione **Wide** para aplicá-lo aos spots existentes. **Fit Trim to Ceiling** corrige o encaixe dos spots próximos a um teto do Builder. Desmarque para manter as alturas.
- **Ceiling Fill** é um preenchimento opcional para a prévia. A partir da 5.1.36, spots novos começam em **6.000 lm** com **35%** de preenchimento. Em **Update Room Lights**, escolha **On** para ajustar a porcentagem, **Off** para tirar o preenchimento ou **Keep Existing** para preservar o nível atual. Os lúmens são uma escala aproximada para o render.

## Luz exterior suave

Em **Room Layout → Lighting → Setup World Lighting**, escolha **Soft Daylight** e ajuste **Intensity**. A luz exterior funciona sem uma foto de fundo e não mexe nas luminárias do cômodo. **Remove Soft Daylight** recupera o ambiente e o fundo que estavam ativos antes do ajuste. As opções **HDRI Environment** e **Sky Texture** continuam disponíveis.

O cromado polido dos assets da biblioteca foi padronizado na origem. Os ajustes de cromado já aplicados a projetos antigos continuam salvos no projeto.

## Ferramentas arquivadas

**FZM Niche AutoCut** e **FZM Vanity Controls** não são mais distribuídas pelo repositório de extensões. O código foi preservado em [archive/extensions](archive/extensions/README.md). Os nichos atuais do **Shower Area** e os controles das vanities atuais fazem parte dos próprios assets; use **Modifiers** no Blender.

## Limites

- Não são acabamentos nem modelos oficiais da Topcan/Besso. Verificar licenças e medidas para obras.
- Shaders foram validados estaticamente, mas não testados em execução dentro do Blender 5.1.2.
- A ferramenta Tile Panels trabalha inicialmente com superfícies retangulares; não substitui paginação construtiva ou cálculo de desperdício.

## Licenças

FZM Tile Panels: MIT (`LICENSE.txt` na extensão). Licenças das extensões arquivadas preservadas com o código.

## Preparar para o visualizador

Abra **FZM Builder → Layout Views → Prepare for Viewer**. Marque os layouts que o cliente poderá ver, escolha o principal e habilite só as opções desejadas. **Export Viewer Package** gera um ZIP local com a configuração aprovada e um GLB por layout. O Blender restaura a visibilidade que estava em uso. O botão não publica nem gera credenciais; a verificação e a publicação acontecem separadamente.

A partir da 5.1.39, o preparador pode incluir **Matte Black** e trocar individualmente o modelo do chuveiro New Life (**Redondo** ou **Quadrado**). Marque apenas as variantes que quer oferecer. O modelo original continua disponível como referência.

A partir da 5.1.40, **Paint Room Walls → Input → BM Favorites** oferece dez referências digitais da Benjamin Moore; **HEX**, **RGB** e as paletas importadas continuam disponíveis. Em **Prepare for Viewer → Approve wall colours**, marque as cores que o cliente poderá testar e adicione outras por HEX, com nome opcional (`Nome=#RRGGBB`). Nenhuma cor é liberada automaticamente.

A partir da 5.1.41, **Prepare for Viewer** também apresenta as pinturas do Builder identificadas no modelo visível como opções não marcadas. Os controles globais de estilo de **rodapé**, **guarnição** e **porta** usam somente os perfis compatíveis já existentes e exportam as peças por layout sem modificar o projeto. Somente folhas de porta Builder v4 compatíveis entram no grupo de portas.

Desde a 5.1.42, **Doors & Windows → Window Prompts** permite escolher Picture, Double Slider, Awning ou Double Hung para uma janela 3D. Picture e Awning podem ter uma divisão adicional vertical ou horizontal. O vidro usa o vidro transparente Besso se ele já estiver disponível no projeto, com alternativa local clara. O casing usa os perfis Flat, Colonial e Step Bevel das portas. Os tipos são mostrados fechados; atualizar os acabamentos não recria o recorte da parede nem muda cenas ao apenas abrir o arquivo.

### Tiles do catálogo FZM

Desde a 5.1.43, **Wall Tiles → Tile Finish** e **Floor Finish → Catalog** oferecem cinco porcelanatos Besso e os seis desenhos Artisan da Tile Shoppes, em três cores cada. Os presets de produto usam o tamanho do fornecedor e uma foto de face por peça; os Artisan são 8 × 8 nominais e 7,87 × 7,87 pol. reais. A paginação e o rejunte continuam ajustáveis. Os genéricos e a foto própria continuam com medidas editáveis. As imagens são prévias do acabamento e são incluídas no arquivo Blender ao aplicar. As fontes e SKUs estão no catálogo de presets do add-on.


**Prévia 5.1.44 — Tile Shoppe:** Antonella White Onyx Honed 12 × 24″ (SKU 1224-68401) e La Marca Statuario Nuovo Honed Hex 2″ (SKU SPMS-68457). Em Floor Finish → Presets escolha o produto; o mosaico ativa a paginação hexagonal e distribui oito faces extraídas da foto oficial, com rejunte independente. Em Wall Tiles / Custom Niche Back → Accent Finish é possível selecionar o mesmo mosaico sem mudar a paginação das paredes. Para a geometria paramétrica externa Shower Area, use a cópia de revisão do asset, que contém o mesmo preset de piso e permite Fundo do nicho → Igual ao piso do box. Os materiais representam visualmente a imagem do fornecedor, não a variação completa de lote ou adequação técnica.
