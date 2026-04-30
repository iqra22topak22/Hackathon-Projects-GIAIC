/**
 * Simple OAuth2 Token Generator - Manual Code Exchange
 * Usage: node get-tokens-simple.js
 */

require('dotenv').config();
const { google } = require('googleapis');
const path = require('path');
const fs = require('fs');
const readline = require('readline');

const SCOPES = ['https://mail.google.com/'];

function getCredentials() {
    const credsPath = process.env.GMAIL_CREDENTIALS || path.join(__dirname, '..', '..', 'credentials.json');
    if (!fs.existsSync(credsPath)) {
        throw new Error(`Credentials file not found at: ${credsPath}`);
    }
    const credentials = JSON.parse(fs.readFileSync(credsPath, 'utf8'));
    return credentials.web || credentials.installed;
}

async function getTokens() {
    const credentials = getCredentials();
    const oauth2Client = new google.auth.OAuth2(
        credentials.client_id,
        credentials.client_secret,
        credentials.redirect_uris[0]
    );

    const authUrl = oauth2Client.generateAuthUrl({
        access_type: 'offline',
        scope: SCOPES,
        prompt: 'consent'
    });

    console.log('\n╔══════════════════════════════════════════════════════════╗');
    console.log('║         Gmail OAuth2 Token Generator                    ║');
    console.log('╠══════════════════════════════════════════════════════════╣');
    console.log('║  STEP 1: Open this URL in your browser:                 ║');
    console.log('║');
    console.log(`║  ${authUrl}`);
    console.log('║');
    console.log('║  STEP 2: Sign in and grant permissions                  ║');
    console.log('║  STEP 3: Copy the code from redirect URL                ║');
    console.log('╚══════════════════════════════════════════════════════════╝\n');

    const rl = readline.createInterface({
        input: process.stdin,
        output: process.stdout,
        terminal: false
    });

    return new Promise((resolve, reject) => {
        rl.question('Paste the authorization code here: ', async (code) => {
            try {
                console.log('\nExchanging code for tokens...\n');
                const { tokens } = await oauth2Client.getToken(code);
                
                console.log('\n╔══════════════════════════════════════════════════════════╗');
                console.log('║              ✓ Tokens Generated Successfully             ║');
                console.log('╠══════════════════════════════════════════════════════════╣');
                console.log('║  Copy these values to .mcp-servers/email-mcp/.env:       ║');
                console.log('╚══════════════════════════════════════════════════════════╝\n');
                
                console.log(`GMAIL_ACCESS_TOKEN=${tokens.access_token}`);
                console.log(`GMAIL_REFRESH_TOKEN=${tokens.refresh_token}`);
                console.log(`GMAIL_TOKEN_EXPIRY=${new Date(tokens.expiry_date).toISOString()}`);
                console.log('');
                
                rl.close();
                resolve(tokens);
            } catch (error) {
                console.error('\n❌ Error exchanging code:', error.message);
                console.error('\nThis might be due to:\n');
                console.error('  1. Invalid or expired code');
                console.error('  2. Code already used (codes are single-use)');
                console.error('  3. Redirect URI mismatch\n');
                rl.close();
                reject(error);
            }
        });
    });
}

getTokens()
    .then(() => console.log('\n✓ Token generation complete!\n'))
    .catch((error) => {
        console.error('Error:', error.message);
        process.exit(1);
    });
