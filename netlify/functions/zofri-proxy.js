const https = require('https');
const http = require('http');

exports.handler = async function(event) {
  if(event.httpMethod !== 'POST') return {statusCode:405,body:'Method Not Allowed'};
  
  const {action, usuario, contrasenia, empresa, token, documentoXML} = JSON.parse(event.body);
  
  let soapBody, endpoint, soapAction;
  
  if(action === 'login') {
    endpoint = 'http://sve-piloto.zofri.cl/svePerfilacionWSN/Sesion';
    soapAction = 'login';
    soapBody = `<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:wsn="http://cl/zofri/sve/prf/wsn">
  <soapenv:Header/>
  <soapenv:Body>
    <wsn:login>
      <wsn:usuario>${usuario}</wsn:usuario>
      <wsn:contrasenia>${contrasenia}</wsn:contrasenia>
      <wsn:empresa>${empresa}</wsn:empresa>
    </wsn:login>
  </soapenv:Body>
</soapenv:Envelope>`;
  } else if(action === 'visar') {
    endpoint = 'http://sve-piloto.zofri.cl/sveProcDocWSN/ProcesarDocumento';
    soapAction = 'visarDocumento';
    soapBody = `<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:wsn="http://cl/zofri/sve/prd/wsn" xmlns:sve="cl.zofri.sve">
  <soapenv:Header>
    <sve:token>${token}</sve:token>
  </soapenv:Header>
  <soapenv:Body>
    <wsn:visarDocumento>
      <wsn:documentoXML><![CDATA[${documentoXML}]]></wsn:documentoXML>
    </wsn:visarDocumento>
  </soapenv:Body>
</soapenv:Envelope>`;
  } else {
    return {statusCode:400, body:'Invalid action'};
  }

  return new Promise((resolve) => {
    const url = new URL(endpoint);
    const options = {
      hostname: url.hostname,
      port: url.port || 80,
      path: url.pathname,
      method: 'POST',
      headers: {
        'Content-Type': 'text/xml;charset=UTF-8',
        'SOAPAction': soapAction,
        'Content-Length': Buffer.byteLength(soapBody)
      }
    };

    const req = http.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        resolve({
          statusCode: 200,
          headers: {'Access-Control-Allow-Origin': '*'},
          body: data
        });
      });
    });

    req.on('error', (e) => {
      resolve({statusCode:500, body: JSON.stringify({error: e.message})});
    });

    req.write(soapBody);
    req.end();
  });
};
