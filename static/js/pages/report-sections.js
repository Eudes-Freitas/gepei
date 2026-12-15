(function() {
  document.querySelectorAll('details.quarterly-report-block').forEach(function(section) {
    section.open = false;
  });
  document.querySelectorAll('[data-report-chart]').forEach(function(box) {
    var data = JSON.parse(document.getElementById(box.dataset.source).textContent);
    var resultData = data.result.map(function(point, index) {
      return index === 0 ? {
        y: point.y,
        marker: {
          symbol: 'diamond',
          radius: 7,
          lineWidth: 2,
          lineColor: '#16839a',
          fillColor: '#fff'
        }
      } : point;
    });
    var series = [{
      name: 'Resultado aferido',
      data: resultData,
      color: '#27a8f2',
      dataLabels: {
        enabled: true,
        format: '{y}',
        y: 18,
        style: {
          fontSize: '10px',
          fontWeight: '600',
          textOutline: 'none',
          color: '#1463a7'
        }
      }
    }];
    if (data.expected.some(function(value) {
        return value !== null;
      })) {
      series.push({
        name: 'Meta do período',
        data: data.expected,
        color: '#697586',
        dashStyle: 'ShortDash',
        dataLabels: {
          enabled: true,
          format: '{y}',
          y: -10,
          style: {
            fontSize: '10px',
            fontWeight: '600',
            textOutline: 'none',
            color: '#4b5563'
          }
        }
      });
    }
    Highcharts.chart(box, {
      chart: {
        type: 'line',
        height: 300
      },
      title: {
        text: 'Evolução do indicador',
        align: 'left',
        style: {
          fontSize: '14px',
          fontWeight: '700'
        }
      },
      credits: {
        enabled: false
      },
      xAxis: {
        categories: data.categories,
        title: {
          text: 'Fim do período de aferição'
        }
      },
      yAxis: {
        title: {
          text: 'Valor'
        }
      },
      tooltip: {
        shared: true,
        valueDecimals: 2
      },
      series: series,
      lang: {
        decimalPoint: ',',
        thousandsSep: '.'
      }
    });
  });
  document.querySelectorAll('.quarterly-report-summary a,.report-section-map a').forEach(function(link) {
    link.addEventListener('click', function(event) {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
        return;
      }
      var target = document.querySelector(link.hash);
      if (target) {
        event.preventDefault();
        if (target.tagName.toLowerCase() === 'details') {
          target.open = true;
        }
        history.replaceState(null, '', link.hash);
        target.scrollIntoView({
          behavior: 'smooth',
          block: 'start'
        });
      }
    });
  });
  var initial = document.querySelector(location.hash);
  if (initial && initial.tagName.toLowerCase() === 'details') {
    initial.open = true;
  }
}());
