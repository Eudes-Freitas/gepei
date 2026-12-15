(function() {
  Highcharts.setOptions({
    lang: {
      decimalPoint: ',',
      thousandsSep: '.'
    }
  });
  var font = {
    fontFamily: 'Inter, Arial, sans-serif'
  };
  document.querySelectorAll('[id^="target-indicator-chart-"]').forEach(function(box) {
    var source = document.getElementById(box.id.replace('target-indicator-chart-', 'target-chart-data-'));
    if (!source) {
      box.outerHTML = '<div class="empty-state"><strong>Sem dados para o gráfico.</strong><span>Registre aferições com resultado numérico para acompanhar a evolução.</span></div>';
      return;
    }
    var data = JSON.parse(source.textContent);
    var series = [{
      name: 'Resultado aferido',
      data: data.result.map(function(point) {
        var item = {
          y: point.y,
          custom: point.tip
        };
        if (point.baseline) {
          item.marker = {
            symbol: 'diamond',
            radius: 7,
            fillColor: '#ffffff',
            lineColor: '#0b7285',
            lineWidth: 3
          };
        }
        return item;
      })
    }];
    if (data.has_expected) {
      series.push({
        name: 'Meta do período',
        data: data.expected,
        dashStyle: 'ShortDash',
        color: '#6b7280'
      });
    }
    Highcharts.chart(box, {
      chart: {
        type: 'line',
        height: 300,
        style: font
      },
      title: {
        text: null
      },
      credits: {
        enabled: false
      },
      legend: {
        enabled: series.length > 1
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
        formatter: function() {
          var lines = ['<b>' + this.x + '</b>'];
          this.points.forEach(function(item) {
            var extra = item.point.custom ? ' (' + item.point.custom + ')' : '';
            lines.push(item.series.name + ': <b>' + Highcharts.numberFormat(item.y, -1) + '</b>' + extra);
          });
          return lines.join('<br/>');
        }
      },
      plotOptions: {
        line: {
          dataLabels: {
            enabled: true
          }
        }
      },
      series: series
    });
  });
}());
