/* RadarAlertas — Seguimiento ligero de visitas por portal y canal */
(function () {
    try {
        if (window.location.protocol === 'file:') return;
        if (window.__radarVisitTracked) return;
        window.__radarVisitTracked = true;

        var sp = new URLSearchParams(window.location.search || '');
        var ref = sp.get('ref') || sp.get('utm_source') || '';
        if (!ref) {
            var r = (document.referrer || '').toLowerCase();
            if (r.indexOf('instagram') >= 0) ref = 'instagram';
            else if (r.indexOf('facebook') >= 0 || r.indexOf('fb.') >= 0) ref = 'facebook';
            else if (r.indexOf('tiktok') >= 0) ref = 'tiktok';
            else if (r.indexOf('youtube') >= 0 || r.indexOf('youtu.be') >= 0) ref = 'youtube';
            else if (r.indexOf('google.') >= 0) ref = 'google_seo';
            else if (r.indexOf('bing.') >= 0) ref = 'bing_seo';
            else if (r.indexOf('t.me') >= 0 || r.indexOf('telegram') >= 0) ref = 'telegram';
            else if (r.indexOf('radaralertas.com') >= 0) ref = 'navegacion_interna';
            else if (r) ref = 'web_externa';
            else ref = 'directo';
        }

        var path = window.location.pathname || '/';
        var url = 'https://radar-alertas-bot.onrender.com/api/visita?ref='
            + encodeURIComponent(ref)
            + '&p=' + encodeURIComponent(path);

        fetch(url, { method: 'GET', mode: 'cors', cache: 'no-cache', keepalive: true })
            .catch(function () {
                fetch(url, { mode: 'no-cors', cache: 'no-cache' }).catch(function () {});
            });
    } catch (e) {}
})();
