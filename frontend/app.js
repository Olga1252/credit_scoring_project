const payloadField = document.getElementById("payload");
const predictButton = document.getElementById("predict-button");
const apiStatus = document.getElementById("api-status");
const resultBlock = document.getElementById("result");
const probabilityElement = document.getElementById("probability");
const predictionText = document.getElementById("prediction-text");
const modelInfo = document.getElementById("model-info");
const errorMessage = document.getElementById("error-message");

const sampleClient = {
  LIMIT_BAL: 20000,
  SEX: 2,
  EDUCATION: 2,
  MARRIAGE: 1,
  AGE: 24,
  PAY_0: 2,
  PAY_2: 2,
  PAY_3: -1,
  PAY_4: -1,
  PAY_5: -2,
  PAY_6: -2,
  BILL_AMT1: 3913,
  BILL_AMT2: 3102,
  BILL_AMT3: 689,
  BILL_AMT4: 0,
  BILL_AMT5: 0,
  BILL_AMT6: 0,
  PAY_AMT1: 0,
  PAY_AMT2: 689,
  PAY_AMT3: 0,
  PAY_AMT4: 0,
  PAY_AMT5: 0,
  PAY_AMT6: 0
};

payloadField.value = JSON.stringify(sampleClient, null, 2);

async function checkApi() {
  try {
    const response = await fetch("/api/health");

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const data = await response.json();
    apiStatus.textContent = data.status;
    apiStatus.className = "status ready";
  } catch (error) {
    apiStatus.textContent = "недоступен";
    apiStatus.className = "status failed";
  }
}

async function predict() {
  resultBlock.classList.add("hidden");
  errorMessage.classList.add("hidden");
  predictButton.disabled = true;
  predictButton.textContent = "Выполняется расчёт…";

  try {
    const payload = JSON.parse(payloadField.value);

    const response = await fetch("/api/predict", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(JSON.stringify(data));
    }

    const probability = Number(data.default_probability);
    probabilityElement.textContent = `${(probability * 100).toFixed(2)}%`;

    predictionText.textContent =
      data.predicted_class === 1
        ? "Повышенный риск дефолта"
        : "Низкий риск дефолта";

    modelInfo.textContent =
      `Модель: ${data.model_name}, версия: ${data.model_version}`;

    resultBlock.classList.remove("hidden");
  } catch (error) {
    errorMessage.textContent = `Ошибка: ${error.message}`;
    errorMessage.classList.remove("hidden");
  } finally {
    predictButton.disabled = false;
    predictButton.textContent = "Рассчитать риск";
  }
}

predictButton.addEventListener("click", predict);
checkApi();