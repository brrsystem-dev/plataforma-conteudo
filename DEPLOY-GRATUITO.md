# Publicar 100% grátis: Render + domínio gratuito
Hospedagem: Render plano Free, Python, HTTPS automático.
Domínio: plataforma.andrefernandescorretor.com.br, subdomínio do domínio que André já tem.
Limites: Render Free dorme após inatividade e demora cerca de 50 segundos para acordar. Banco SQLite é efêmero, dados voltam do zero a cada deploy. Uso só do André, com senha. Não é produção multiusuário, sem LGPD completa. Sem logo e foto oficiais, exportação final travada.
Passos: 1) Suba esta pasta para o GitHub. 2) No Render, New Web Service, plano Free, Python 3.12. 3) Build: pip install -r requirements.txt. Start: python app.py. 4) Environment: PUBLIC_HOST=plataforma.andrefernandescorretor.com.br, PLATAFORMA_SENHA forte só do André, PLATAFORMA_SEGREDO gerado. 5) Abra o endereço, login e teste gerar uma semana.
Domínio: no Render, Custom Domains, adicione plataforma.andrefernandescorretor.com.br e copie o destino CNAME. No Cloudflare, conta brr.system@gmail.com, zona andrefernandescorretor.com.br, CNAME nome plataforma para o destino do Render, proxy desligado no primeiro teste. Aguarde DNS e TLS.
