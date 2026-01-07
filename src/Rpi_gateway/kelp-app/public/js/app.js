const socket = io();

socket.on('update', (count, running) => {
  document.getElementById('counter').innerText = count;
  document.getElementById('running').innerText = running;
  /* Event listener */
  document.getElementById("numberOfRegisters").addEventListener('change', updateTagsInput);
  document.getElementById("modbusAddress").addEventListener('change', validateModbusAddress);
  document.getElementById("pollingInterval").addEventListener('change', validatePollingInterval);
  document.getElementById("timeout").addEventListener('change', validateTimeout);
  document.getElementById("startingAddress").addEventListener('change', validateStartingAddress);
 
  if (!running){
    document.getElementById('running').style.backgroundColor = "#fc0349"; // red
  }
  else{
    document.getElementById('running').style.backgroundColor = "#03fc62"; // green
  }

    /* Functions */
  function validateModbusAddress(){
    var inputValue = document.getElementById("modbusAddress").value;
    if (inputValue <= 0 || inputValue > 247){
      alert("Valid Address Values are: 1 - 247!");
      document.getElementById("modbusAddress").value = 1;
      return;
    }   
  }
  function validatePollingInterval(){
    var inputValue = document.getElementById("pollingInterval").value;
    if (inputValue <= 0 || inputValue > 86400){
      alert("Valid Address Values are: 1 - 86400!");
      document.getElementById("pollingInterval").value = 1;
      return;
    }
  }
  function validateTimeout(){ 
    var inputValue = document.getElementById("timeout").value;
    if (inputValue <= 0 || inputValue > 180){
      alert("Valid Address Values are: 1 - 180!");
      document.getElementById("timeout").value = 1;
      return;
    }
  }
  function validateStartingAddress(){ 
    var inputValue = document.getElementById("startingAddress").value;
    if (inputValue < 0 || inputValue > 9999){
      alert("Valid Starting Address Values are: 0 - 9999!");
      document.getElementById("startingAddress").value = 0;
      return; 
    }
  }
  function updateTagsInput(){   
    var number = document.getElementById("numberOfRegisters").value;
    var container = document.getElementById("tagContainer");
    if (number <= 0 || number > 125) {
      alert("Valid number of registers are: 1 - 125!");
      document.getElementById("numberOfRegisters").value = 1;
      return;
    }    
    while (container.hasChildNodes()) {
      container.removeChild(container.lastChild);
    }
    for (i=0; i < number; i++) {
      // Append a node with text
      container.appendChild(document.createTextNode("Register " + i + ":"));
      // Create an <select> element, set its type and name attributes
      var select = document.createElement("select");
      select.setAttribute("name", "selectChildren");
      select.setAttribute("id", "selectChildren" + i);

      var option1 = document.createElement("option");
      option1.setAttribute("value", "Temperature");
      option1.innerHTML = "Temperature";
      select.appendChild(option1);

      var option2 = document.createElement("option");
      option2.setAttribute("value", "Turbidity");
      option2.innerHTML = "Turbidity";
      select.appendChild(option2);

      var option3 = document.createElement("option");
      option3.setAttribute("value", "pH");
      option3.innerHTML = "pH";
      select.appendChild(option3);

      container.appendChild(select);
      // Append a line break 
      container.appendChild(document.createElement("br"));      
    }
    container.appendChild(document.createElement("br"));
  }    
});
