const path = require('path');

module.exports = {
  apps: [
    {
      name: 'whatsapp-agent',
      script: 'whatsapp_watcher.py',
      interpreter: 'python',
      cwd: __dirname,
      env: {
        PYTHONUNBUFFERED: '1',
        WHATSAPP_WATCH_ENABLED: 'true'
      },
      error_file: './Logs/pm2_whatsapp.err.log',
      out_file: './Logs/pm2_whatsapp.out.log',
      log_date_format: 'YYYY-MM-DD HH:mm:ss',
      merge_logs: true,
      autorestart: true,
      watch: false,
      max_memory_restart: '500M',

      // Restart on crash
      restart_delay: 4000,

      // Number of instances (keep at 1 for WhatsApp)
      instances: 1,
      exec_mode: 'fork'
    }
  ]
};
