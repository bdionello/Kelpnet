const express = require('express');
const app = express();
const http = require('http').Server(app);
const io = require('socket.io')(http);
const fs = require('fs');
const bodyParser = require('body-parser');
const { parse } = require('querystring');

app.set('view engine', 'ejs');
app.use(express.static('public'));
app.use(bodyParser.urlencoded({ extended: true }));


let authorized = false;
let config = {};
let modbusCommands = [];
let portConfig = {
  "port1": {
    "Baud Rate": 9600,
    "Data Bits": 8,
    "Parity": "None",
    "Stop Bits": 1
  },
  "port2": {
    "Baud Rate": 9600,
    "Data Bits": 8,
    "Parity": "None",
    "Stop Bits": 1    
  }
};
let deviceSettings = {
  "site_id": "site_id",
  "device_id": "device_id",
  "deviceMode": "gateway" 
}
let status = { 
  "running": false,
  "callout": 0,
  "saved": false,
}

// Load modbus commands from JSON file
if (fs.existsSync('kelpConfig.json')) {
  const data = fs.readFileSync('kelpConfig.json');
  config = JSON.parse(data)
  modbusCommands = config["modbusCommands"];
  portConfig = config["portConfiguration"];
  deviceSettings = config["deviceSettings"];
}

// Route to Login Page
app.get('/', (req, res) => {
  res.sendFile(__dirname + '/static/login.html');
});

// Render the main page
app.get('/config', (req, res) => {
  if (authorized){
    res.render('index', { modbusCommands, status, portConfig, deviceSettings });
  } 
  else{
    res.send('Unauthorized Access');
  } 
});

app.post('/login', (req, res) => {
  // Login Code Here
  let username = req.body.username;
  let password = req.body.password;
  if (username == 'usr' && password == 'pwd'){ 
    authorized = true;   
    res.redirect('/config');
       
  }
  else{
    res.send(`Username: ${username} or password is incorrect`);
  }  
});

// Add a new modbus command
app.post('/add', (req, res) => {
  const newCommand = {
    "Port Selection": req.body.portSelection,
    "Modbus Address": parseInt(req.body.modbusAddress),
    "Polling Interval": parseInt(req.body.pollingInterval),
    "Timeout": parseInt(req.body.timeout),
    "Function": req.body.modbusFunction,
    "Starting Address": parseInt(req.body.startingAddress),
    "Number of Registers": parseInt(req.body.numberOfRegisters),
    "Tag Names": []
  };
  for (i=0; i < req.body.numberOfRegisters; i++) {
    if (req.body.numberOfRegisters > 1 ){
      newCommand['Tag Names'].push(req.body.selectChildren[i]);
    }
    else{
      newCommand['Tag Names'].push(req.body.selectChildren);
    }    
  }    
  console.log(newCommand);
  modbusCommands.push(newCommand);
  status['saved'] = false;  
  res.redirect('/config');
});

app.post('/setport', (req, res) => { 
  portConfig["port1"] = {
    "Baud Rate": parseInt(req.body.baudRate1),
    "Data Bits": parseInt(req.body.dataBits1),
    "Parity": req.body.parity1,
    "Stop Bits": parseInt(req.body.stopBits1),
  };
  portConfig["port2"] = {
    "Baud Rate": parseInt(req.body.baudRate2),
    "Data Bits": parseInt(req.body.dataBits2),
    "Parity": req.body.parity2,
    "Stop Bits": parseInt(req.body.stopBits2),
  };
  status['saved'] = false;

  res.redirect('/config');
});

// Remove a modbus command
app.post('/remove', (req, res) => {
  const index = parseInt(req.body.index);
  modbusCommands.splice(index, 1);
  status['saved'] = false;
  
  res.redirect('/config');
});

// Save Config command
app.post('/save', (req, res) => {
  saveConfiguration();
  status['saved'] = true;
  
  res.redirect('/config');
});

// Submit Mode command
app.post('/setdevice', (req, res) => {
  deviceSettings.site_id = req.body.siteidSelection;
  deviceSettings.device_id = req.body.deviceidSelection;
  deviceSettings.deviceMode = req.body.modeSelection;

  status['saved'] = false;
  
  res.redirect('/config');
});

//python Status
app.post('/status', (req, res) => {
  status['running'] = true;
  status['callout'] = 10;
  res.json(status);

}); 

// Save modbus commands to JSON file
function saveConfiguration() {
  config["deviceSettings"] = deviceSettings;
  config["modbusCommands"] = modbusCommands;
  config["portConfiguration"] = portConfig;
  fs.writeFileSync('kelpConfig.json', JSON.stringify(config, null, 2));
}

io.on('connection', (socket) => {
  console.log('KelpApp: A user connected');

  let count = 0;
  const interval = setInterval(() => {
    count++;
    socket.emit('update', count, status['running']);
    if (count == 100) {                   
      count = 0;
    }
    status['callout'] -= 1;
    if (status['callout'] <= 0)
    {
      status['running'] = false;
    }
  }, 1000);

  socket.on('disconnect', () => {
    console.log('KelpApp: A user disconnected');
    clearInterval(interval);
  });
});

// Start the server
http.listen(3000, () => {
  console.log('KelpApp: Server started on http://localhost:3000');
});
