# Régua do Industrial

Acompanha o nível do **Rio Paraibuna** perto do **Bairro Industrial, em Juiz de Fora (MG)**, com dados do Cemaden. A página foi feita para qualquer pessoa entender de relance, com letras grandes e linguagem simples:

- a resposta logo no topo: **o rio está subindo, baixando ou parado**, e se está rápido ou devagar;
- a altura do rio agora, numa faixa de cores (normal, atenção, transborda);
- um desenho animado do rio contra uma régua, com uma casa em tamanho real na margem;
- "E daqui para frente?": uma previsão simples de quando o rio para de subir ou volta para dentro da margem;
- "O que fazer agora", conforme a altura do rio, e botões para ligar 199 e 193;
- se está chovendo na cidade ou rio acima;
- "A sua rua": você salva a altura do rio em que a água chega na sua rua, e a página passa a usar esse número;
- em "Mais detalhes": o gráfico das últimas 24 horas e a chuva em cada medidor.

**Site:** https://nathang546-cmyk.github.io/regua-industrial/

> Em emergência, não espere a régua: **199** Defesa Civil · **193** Bombeiros. Mande seu CEP por SMS para **40199** para receber os alertas oficiais. As estimativas daqui são aproximadas e não substituem os avisos da Defesa Civil.

## De onde vêm os dados

- **Nível do rio:** estação hidrológica do Cemaden no Rio Paraibuna em Juiz de Fora (código 313670215H), a mais próxima do Industrial. O sensor mede a distância até a água; o nível é `offset − distância`, como no gráfico do próprio Cemaden.
- **Cotas de atenção, alerta e transbordamento:** as que o Cemaden informa para essa estação.
- **Chuva:** pluviômetros do Cemaden em Juiz de Fora.
- Os horários do Cemaden vêm em UTC; a página mostra no horário de Brasília.

## Como funciona

O site é atualizado pelo GitHub Actions ([`.github/workflows/atualizar.yml`](.github/workflows/atualizar.yml)): a cada 10 minutos ele roda `monitor_industrial.py --gerar`, que busca os dados no Cemaden e publica `index.html` + `dados.json` no GitHub Pages. O GitHub pode atrasar essas execuções alguns minutos. Se o Cemaden não responder, o site anterior continua no ar e a página avisa que a leitura está velha.

Os horários agendados do GitHub param sozinhos depois de 60 dias sem nenhuma atividade no repositório. Para reativar, abra a aba **Actions** e ligue o workflow de novo.

## Rodar no computador

Só precisa de Python 3 (sem bibliotecas extras):

```
python monitor_industrial.py
```

Abra http://localhost:8765. Para abrir no celular pelo mesmo Wi-Fi:

```
python monitor_industrial.py --rede
```

No modo local, a busca no Cemaden é a cada 5 minutos, e o alarme sonoro da página funciona enquanto ela estiver aberta.
