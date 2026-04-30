/**
 * OAuth2 Token Generator for Gmail MCP Server
 * Run this script to get access_token and refresh_token
 * 
 * Usage: node get-tokens.js
 */

require('dotenv').config();
const { google } = require('googleapis');
const path = require('path');
const fs = require('fs');
const http = require('http');
const url = require('url');

// Scopes for Gmail API
const SCOPES = ['https://mail.google.com/'];

function getCredentials() {
    const credsPath = process.env.GMAIL_CREDENTIALS || path.join(__dirname, '..', '..', 'credentials.json');
    
    if (!fs.existsSync(credsPath)) {
        throw new Error(`Credentials file not found at: ${credsPath}`);
    }
    
    const credentials = JSON.parse(fs.readFileSync(credsPath, 'utf8'));
    return credentials.web || credentials.installed;
}

async function getAccessToken() {
    const credentials = getCredentials();
    
    const oauth2Client = new google.auth.OAuth2(
        credentials.client_id,
        credentials.client_secret,
        'http://localhost:3000/oauth2callback'
    );
    
    const authUrl = oauth2Client.generateAuthUrl({
        access_type: 'offline',
        scope: SCOPES,
        prompt: 'consent'
    });
    
    console.log('\n╔══════════════════════════════════════════════════════════╗');
    console.log('║         Gmail OAuth2 Token Generator                    ║');
    console.log('╠══════════════════════════════════════════════════════════╣');
    console.log('║                                                          ║');
    console.log('║  1. Open this URL in your browser:                       ║');
    console.log(`║  ${authUrl}  ║`);
    console.log('║                                                          ║');
    console.log('║  2. Sign in with your Google account                     ║');
    console.log('║  3. Grant permissions                                    ║');
    console.log('║  4. You will be redirected to localhost:3000             ║');
    console.log('║                                                          ║');
    console.log('╚══════════════════════════════════════════════════════════╝\n');
    
    return new Promise((resolve, reject) => {
        const server = http.createServer(async (req, res) => {
            try {
                const parsedUrl = url.parse(req.url, true);
                
                if (parsedUrl.pathname === '/oauth2callback') {
                    const { code } = parsedUrl.query;
                    
                    if (!code) {
                        res.writeHead(400);
                        res.end('Error: No authorization code received');
                        server.close();
                        reject(new Error('No authorization code received'));
                        return;
                    }
                    
                    console.log('\nReceived authorization code, exchanging for tokens...\n');
                    
                    const { tokens } = await oauth2Client.getToken(code);
                    
                    oauth2Client.setCredentials(tokens);
                    
                    res.writeHead(200, { 'Content-Type': 'text/html' });
                    res.end(`
                        <html>
                            <body style="font-family: Arial; padding: 50px; text-align: center;">
                                <h1 style="color: #4CAF50;">✓ Success!</h1>
                                <p>OAuth2 tokens received successfully.</p>
                                <p>You can close this window and return to the terminal.</p>
                            </body>
                        </html>
                    `);
                    
                    server.close();
                    
                    console.log('\n╔══════════════════════════════════════════════════════════╗');
                    console.log('║              OAuth2 Tokens Generated                     ║');
                    console.log('╠══════════════════════════════════════════════════════════╣');
                    console.log('\nCopy these values to your .env file:\n');
                    console.log(`GMAIL_ACCESS_TOKEN=${tokens.access_token}`);
                    console.log(`GMAIL_REFRESH_TOKEN=${tokens.refresh_token}`);
                    console.log(`GMAIL_TOKEN_EXPIRY=${new Date(tokens.expiry_date).toISOString()}`);
                    console.log('\n╚══════════════════════════════════════════════════════════╝\n');
                    
                    resolve(tokens);
                } else {
                    res.writeHead(404);
                    res.end('Not found');
                }
            } catch (error) {
                res.writeHead(500);
                res.end(`Error: ${error.message}`);
                server.close();
                reject(error);
            }
        });
        
        server.listen(3000, () => {
            console.log('Local server started on http://localhost:3000');
        });
    });
}

// Main execution
console.log('\nStarting OAuth2 token generation...\n');

getAccessToken()
    .then(() => {
        console.log('Token generation complete!\n');
    })
    .catch((error) => {
        console.error('Error:', error.message);
        process.exit(1);
    });
