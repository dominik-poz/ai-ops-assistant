git clone ...
chmod +x deployment/setup.sh
./deployment/setup.sh

sudo cp deployment/nginx/ai-ops-assistant.conf \
/etc/nginx/sites-available/

sudo ln -s \
/etc/nginx/sites-available/ai-ops-assistant.conf \
/etc/nginx/sites-enabled/

sudo nginx -t
sudo systemctl restart nginx

sudo certbot --nginx \
-d demlabs.pl \
-d www.demlabs.pl