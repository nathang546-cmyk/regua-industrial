# Água no Industrial

Mostra a água no **Bairro Industrial, em Juiz de Fora (MG)**, com a medição do Rio Paraibuna feita pelo Cemaden e uma previsão para as próximas 24 horas. Feita para qualquer pessoa entender de relance:

- a resposta logo no topo: **a água está subindo, baixando ou parada**, e se é rápido ou devagar;
- uma cena da rua, com casas e uma pessoa em tamanho real, mostrando até onde a água chega. Dá para tocar nos horários (11h, 14h, amanhã 8h…) e ver como a água deve estar;
- "Previsão da água": quando o rio deve voltar para dentro da margem, com um gráfico das últimas 12 horas e das próximas 24 (com a faixa onde a água pode ficar) e a chuva medida e prevista;
- "O que fazer agora", conforme a altura da água, e botões para ligar 199 e 193;
- "A água na sua rua": um botão para guardar a altura em que a água chegou na sua rua. A partir daí a página mostra a água na sua rua e apita quando ela voltar.

### Como a previsão é feita

É uma conta simples, feita na própria página, não uma previsão oficial: a água continua baixando no ritmo das últimas horas (curva de recessão) e a chuva prevista pelo [Open-Meteo](https://open-meteo.com/) para a cidade e para o norte (rio acima) soma um pouco, com cerca de 2 horas de atraso. A faixa clara mostra de "sem chuva e baixando mais rápido" até "chuva mais forte e baixando mais devagar".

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
